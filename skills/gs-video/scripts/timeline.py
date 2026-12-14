#!/usr/bin/env python3
"""Write a cut list as timeline files that editors open with every clip still editable.

Usage:
  python3 timeline.py cut.json -o out/rough-cut
  -> out/rough-cut.fcpxml  Final Cut Pro and DaVinci Resolve (FCPXML 1.9)
     out/rough-cut.xml     Premiere Pro and Resolve (Final Cut Pro 7 XML, xmeml v5)
     out/rough-cut.edl     anything that reads CMX3600 (V1 only)

The cut list (JSON):
  {
    "name": "Launch reel",
    "fps": "29.97",            23.976, 24, 25, 29.97, 30, 50, 59.94 or 60
    "width": 1080, "height": 1920,
    "drop_frame": false,       29.97 and 59.94 only
    "start_timecode": "01:00:00:00",  Premiere XML and EDL; FCPXML starts at 0
    "sample_rate": 48000,
    "tracks": [
      {"type": "video", "clips": [          V1, the main story
        {"file": "interview.mp4", "in": 12.4, "out": 18, "start": 0}
      ]},
      {"type": "video", "clips": [...]},    V2, overlays such as b-roll
      {"type": "audio", "clips": [...]}     music or extra sound
    ],
    "media": {"interview.mp4": {"duration": 95.2, "audio": true, "timecode": "00:00:00:00"}}
  }

Times: a number is seconds, "HH:MM:SS:FF" is a timecode and "120f" is frames. "in" and "out"
are measured from the start of the source file and "start" from the start of the timeline;
every time snaps to the nearest frame. A video clip carries its own sound, linked to the
picture, when its source has audio: by default on the first video track only. Set
"audio": true or false on a clip to change that.

Relative file paths resolve against the cut list's folder, and every path is written as an
absolute file:// URL. Source details come from ffprobe; anything in "media" overrides it and
is required when ffprobe is missing. Sources should share the timeline's frame rate.

Needs only Python 3.8+. Nothing is installed and no source file is touched.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction
from urllib.parse import quote

RATES = {
    "23.976": (24, True),
    "23.98": (24, True),
    "24": (24, False),
    "25": (25, False),
    "29.97": (30, True),
    "30": (30, False),
    "50": (50, False),
    "59.94": (60, True),
    "60": (60, False),
}


class CutError(Exception):
    pass


class Rate:
    def __init__(self, value, drop_frame=False):
        key = str(value).strip()
        if key in ("24000/1001",):
            key = "23.976"
        elif key in ("30000/1001",):
            key = "29.97"
        elif key in ("60000/1001",):
            key = "59.94"
        elif re.fullmatch(r"\d+(\.0+)?", key):
            key = str(int(float(key)))
        if key not in RATES:
            raise CutError(
                "fps must be one of 23.976, 24, 25, 29.97, 30, 50, 59.94 or 60, not %r" % value
            )
        self.timebase, self.ntsc = RATES[key]
        self.fps = Fraction(self.timebase * 1000, 1001) if self.ntsc else Fraction(self.timebase)
        if drop_frame and self.timebase not in (30, 60) or drop_frame and not self.ntsc:
            raise CutError("drop_frame is only for 29.97 and 59.94 fps")
        self.drop_frame = bool(drop_frame)

    # FCPXML writes times as rational seconds; NTSC rates use the 1001 timescale.
    def rational(self, frames):
        if frames == 0:
            return "0s"
        if self.ntsc:
            return "%d/%ds" % (frames * 1001, self.timebase * 1000)
        return "%d/%ds" % (frames * 100, self.timebase * 100)

    def frame_duration(self):
        return "1001/%ds" % (self.timebase * 1000) if self.ntsc else "100/%ds" % (self.timebase * 100)

    # Half rounds up, so a clip ending at 2.5 s and the next starting there meet on one frame.
    def frames_from_seconds(self, seconds):
        return int(Fraction(str(seconds)) * self.fps + Fraction(1, 2))

    def timecode(self, frames):
        if frames < 0:
            raise CutError("negative timecode")
        tb = self.timebase
        sep = ":"
        if self.drop_frame:
            sep = ";"
            drop = 2 if tb == 30 else 4
            per_10min = tb * 600 - drop * 9
            per_min = tb * 60 - drop
            tens, rem = divmod(frames, per_10min)
            frames += drop * 9 * tens
            if rem > drop:
                frames += drop * ((rem - drop) // per_min)
        ff = frames % tb
        ss = (frames // tb) % 60
        mm = (frames // (tb * 60)) % 60
        hh = (frames // (tb * 3600)) % 24
        return "%02d:%02d:%02d%s%02d" % (hh, mm, ss, sep, ff)

    def frames_from_timecode(self, text):
        match = re.fullmatch(r"(\d{1,2}):(\d{2}):(\d{2})([:;.])(\d{2})", text.strip())
        if not match:
            raise CutError("not a timecode: %r" % text)
        hh, mm, ss, sep, ff = match.groups()
        hh, mm, ss, ff = int(hh), int(mm), int(ss), int(ff)
        tb = self.timebase
        if ff >= tb or ss >= 60 or mm >= 60:
            raise CutError("timecode out of range for %s fps: %r" % (self.label(), text))
        frames = ((hh * 60 + mm) * 60 + ss) * tb + ff
        if sep == ";" or self.drop_frame:
            if not self.ntsc or tb not in (30, 60):
                raise CutError("drop-frame timecode %r needs 29.97 or 59.94 fps" % text)
            drop = 2 if tb == 30 else 4
            minutes = hh * 60 + mm
            frames -= drop * (minutes - minutes // 10)
        return frames

    def label(self):
        return {24: "23.976", 30: "29.97", 60: "59.94"}[self.timebase] if self.ntsc else str(self.timebase)


def parse_time(value, rate, what):
    if isinstance(value, bool) or value is None:
        raise CutError("%s is missing or not a time" % what)
    if isinstance(value, (int, float)):
        frames = rate.frames_from_seconds(value)
    elif isinstance(value, str) and re.fullmatch(r"\d+f", value.strip()):
        frames = int(value.strip()[:-1])
    elif isinstance(value, str) and ":" in value or isinstance(value, str) and ";" in value:
        frames = rate.frames_from_timecode(value)
    elif isinstance(value, str):
        try:
            frames = rate.frames_from_seconds(float(value))
        except ValueError:
            raise CutError("%s is not a time: %r" % (what, value))
    else:
        raise CutError("%s is not a time: %r" % (what, value))
    if frames < 0:
        raise CutError("%s is negative" % what)
    return frames


def file_url(path, localhost=False):
    """file:///Users/a/b.mp4, or file://localhost/... which Premiere's XML expects."""
    posix = path.replace("\\", "/")
    if re.match(r"^[A-Za-z]:/", posix):
        posix = "/" + posix
    return ("file://localhost" if localhost else "file://") + quote(posix, safe="/:")


def probe(path):
    if shutil.which("ffprobe") is None:
        return None
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries",
            "format=duration:format_tags=timecode:stream=codec_type,width,height,channels,"
            "sample_rate,r_frame_rate,duration:stream_tags=timecode",
            "-of", "json", path,
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise CutError("ffprobe could not read %s: %s" % (path, result.stderr.strip()))
    data = json.loads(result.stdout or "{}")
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    timecode = (fmt.get("tags") or {}).get("timecode")
    for stream in streams:
        timecode = timecode or (stream.get("tags") or {}).get("timecode")
    duration = fmt.get("duration") or (video or audio or {}).get("duration")
    info = {"duration": float(duration) if duration else None, "video": video is not None,
            "audio": audio is not None}
    if video:
        info["width"], info["height"] = video.get("width"), video.get("height")
        info["source_fps"] = video.get("r_frame_rate")
    if audio:
        info["channels"] = audio.get("channels") or 2
        info["sample_rate"] = int(audio.get("sample_rate") or 48000)
    if timecode:
        info["timecode"] = timecode
    return info


class Media:
    def __init__(self, index, path, info, rate):
        self.index = index
        self.path = path
        self.name = os.path.basename(path)
        self.stem = os.path.splitext(self.name)[0]
        if info.get("duration") is None:
            raise CutError("unknown duration for %s; add it under \"media\"" % path)
        self.frames = int(Fraction(str(info["duration"])) * rate.fps)
        self.has_video = bool(info.get("video", True))
        self.has_audio = bool(info.get("audio", True))
        self.width = info.get("width")
        self.height = info.get("height")
        self.channels = int(info.get("channels") or 2)
        self.sample_rate = int(info.get("sample_rate") or 48000)
        self.tc_start = rate.frames_from_timecode(info["timecode"]) if info.get("timecode") else 0
        source_fps = info.get("source_fps")
        if source_fps and self.has_video:
            num, _, den = str(source_fps).partition("/")
            fps = Fraction(int(num), int(den or 1)) if int(den or 1) else None
            if fps and abs(float(fps - rate.fps)) > 0.01:
                print(
                    "warning: %s runs at %.3f fps, not the timeline's %s; conform it with ffmpeg "
                    "for frame-accurate cuts" % (self.name, float(fps), rate.label()),
                    file=sys.stderr,
                )


class Clip:
    def __init__(self, media, src_in, src_out, start, name, audio, video, track_kind):
        self.media = media
        self.src_in = src_in
        self.src_out = src_out
        self.start = start
        self.name = name
        self.audio = audio
        self.video = video
        self.track_kind = track_kind

    @property
    def length(self):
        return self.src_out - self.src_in

    @property
    def end(self):
        return self.start + self.length


class Cut:
    def __init__(self, data, base_dir):
        if not isinstance(data, dict):
            raise CutError("the cut list must be a JSON object")
        self.name = str(data.get("name") or "Rough cut")
        self.rate = Rate(data.get("fps", 25), data.get("drop_frame", False))
        self.width = int(data.get("width") or 1920)
        self.height = int(data.get("height") or 1080)
        self.sample_rate = int(data.get("sample_rate") or 48000)
        self.tc_start = self.rate.frames_from_timecode(str(data.get("start_timecode", "01:00:00:00")))
        overrides = {}
        for key, value in (data.get("media") or {}).items():
            overrides[self._abs(key, base_dir)] = value
        self.media = {}
        self.video_tracks = []
        self.audio_tracks = []
        tracks = data.get("tracks")
        if not isinstance(tracks, list) or not tracks:
            raise CutError("add at least one track")
        for t_index, track in enumerate(tracks):
            kind = track.get("type")
            if kind not in ("video", "audio"):
                raise CutError("track %d: type must be video or audio" % (t_index + 1))
            first_video = kind == "video" and not self.video_tracks
            clips = []
            for c_index, raw in enumerate(track.get("clips") or []):
                where = "track %d clip %d" % (t_index + 1, c_index + 1)
                if not raw.get("file"):
                    raise CutError("%s: file is missing" % where)
                path = self._abs(raw["file"], base_dir)
                media = self._media(path, overrides, where)
                src_in = parse_time(raw.get("in", 0), self.rate, where + " in")
                src_out = parse_time(raw.get("out"), self.rate, where + " out")
                start = parse_time(raw.get("start"), self.rate, where + " start")
                if src_out <= src_in:
                    raise CutError("%s: out must come after in" % where)
                if src_out > media.frames:
                    raise CutError(
                        "%s: out is past the end of %s (%s frames long)" % (where, media.name, media.frames)
                    )
                if kind == "video":
                    if not media.has_video:
                        raise CutError("%s: %s has no picture; put it on an audio track" % (where, media.name))
                    audio = raw.get("audio", first_video) and media.has_audio
                    clip = Clip(media, src_in, src_out, start, raw.get("name") or media.stem,
                                bool(audio), True, kind)
                else:
                    if not media.has_audio:
                        raise CutError("%s: %s has no sound" % (where, media.name))
                    clip = Clip(media, src_in, src_out, start, raw.get("name") or media.stem,
                                True, False, kind)
                clips.append(clip)
            clips.sort(key=lambda c: c.start)
            for before, after in zip(clips, clips[1:]):
                if after.start < before.end:
                    raise CutError(
                        "track %d: %s overlaps %s; move one to another track"
                        % (t_index + 1, after.name, before.name)
                    )
            (self.video_tracks if kind == "video" else self.audio_tracks).append(clips)
        if not self.video_tracks or not self.video_tracks[0]:
            raise CutError("the first video track (V1) needs at least one clip")
        self.duration = max(c.end for track in self.video_tracks + self.audio_tracks for c in track)

    @staticmethod
    def _abs(path, base_dir):
        path = os.path.expanduser(str(path))
        if re.match(r"^[A-Za-z]:[\\/]", path) or path.startswith("\\\\"):
            return path
        return os.path.normpath(os.path.join(base_dir, path))

    def _media(self, path, overrides, where):
        if path not in self.media:
            info = {}
            if os.path.exists(path):
                info = probe(path) or {}
            elif path not in overrides:
                raise CutError("%s: %s does not exist" % (where, path))
            info.update(overrides.get(path) or {})
            self.media[path] = Media(len(self.media) + 1, path, info, self.rate)
        return self.media[path]

    def tc_format(self):
        return "DF" if self.rate.drop_frame else "NDF"


def pretty(root, doctype):
    if hasattr(ET, "indent"):
        ET.indent(root, space="  ")
    body = ET.tostring(root, encoding="unicode")
    return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE %s>\n%s\n' % (doctype, body)


def sub(parent, tag, text=None, **attrs):
    element = ET.SubElement(parent, tag, {k: str(v) for k, v in attrs.items() if v is not None})
    if text is not None:
        element.text = str(text)
    return element


# --- FCPXML 1.9 -------------------------------------------------------------------------------


def write_fcpxml(cut):
    # tcStart stays 0s: whether spine offsets count from a non-zero tcStart differs between
    # readers, and a wrong guess shifts every clip by an hour. Premiere XML and EDL keep start_timecode.
    r = cut.rate
    root = ET.Element("fcpxml", version="1.9")
    resources = sub(root, "resources")
    formats = {}

    def format_id(width, height):
        key = (width or cut.width, height or cut.height)
        if key not in formats:
            formats[key] = "r%d" % (len(formats) + 1)
            sub(resources, "format", id=formats[key], frameDuration=r.frame_duration(),
                width=key[0], height=key[1], colorSpace="1-1-1 (Rec. 709)")
        return formats[key]

    format_id(cut.width, cut.height)
    assets = {}
    for media in cut.media.values():
        asset_id = "a%d" % media.index
        assets[media.path] = asset_id
        attrs = dict(
            id=asset_id, name=media.stem,
            uid=hashlib.md5(media.path.encode("utf-8")).hexdigest().upper(),
            start=r.rational(media.tc_start), duration=r.rational(media.frames),
            hasVideo="1" if media.has_video else "0",
            hasAudio="1" if media.has_audio else "0",
        )
        if media.has_video:
            attrs["format"] = format_id(media.width, media.height)
            attrs["videoSources"] = "1"
        if media.has_audio:
            attrs.update(audioSources="1", audioChannels=media.channels, audioRate=media.sample_rate)
        asset = sub(resources, "asset", **attrs)
        sub(asset, "media-rep", kind="original-media", src=file_url(media.path))
        # Resolve ignores srcEnable, so clips that use only the picture or only the sound
        # point at a second asset for the same file that has just that part.
        if media.has_video and media.has_audio:
            for part, drop in (("video", "Audio"), ("audio", "Video")):
                part_attrs = dict(attrs, id="%s%s" % (asset_id, part[0]),
                                  uid=hashlib.md5(("%s#%s" % (media.path, part)).encode("utf-8")).hexdigest().upper())
                part_attrs["has" + drop] = "0"
                if drop == "Video":
                    for key in ("format", "videoSources"):
                        part_attrs.pop(key, None)
                else:
                    for key in ("audioSources", "audioChannels", "audioRate"):
                        part_attrs.pop(key, None)
                part_asset = sub(resources, "asset", **part_attrs)
                sub(part_asset, "media-rep", kind="original-media", src=file_url(media.path))
                assets[(media.path, part)] = part_attrs["id"]

    library = sub(root, "library")
    event = sub(library, "event", name=cut.name)
    project = sub(event, "project", name=cut.name)
    sequence = sub(project, "sequence", format=formats[(cut.width, cut.height)],
                   duration=r.rational(cut.duration), tcStart="0s",
                   tcFormat=cut.tc_format(), audioLayout="stereo",
                   audioRate="%dk" % (cut.sample_rate // 1000) if cut.sample_rate % 1000 == 0 else "48k")
    spine = sub(sequence, "spine")

    # The spine is V1 with gaps filled, so every connected clip has a parent covering its start.
    parents = []
    cursor = 0
    for clip in cut.video_tracks[0] + [None]:
        stop = cut.duration if clip is None else clip.start
        if stop > cursor:
            gap = sub(spine, "gap", name="Gap", offset=r.rational(cursor), start="0s",
                      duration=r.rational(stop - cursor))
            parents.append((cursor, stop, 0, gap))
        if clip is None:
            break
        element = asset_clip(cut, clip, assets, offset=clip.start, lane=None)
        spine.append(element)
        parents.append((clip.start, clip.end, clip.media.tc_start + clip.src_in, element))
        cursor = clip.end

    def attach(clip, lane):
        for begin, finish, local_start, parent in parents:
            if begin <= clip.start < finish:
                local = local_start + (clip.start - begin)
                parent.append(asset_clip(cut, clip, assets, offset=local, lane=lane))
                return
        raise CutError("%s starts after the timeline ends" % clip.name)

    for lane, track in enumerate(cut.video_tracks[1:], start=1):
        for clip in track:
            attach(clip, lane)
    for lane, track in enumerate(cut.audio_tracks, start=1):
        for clip in track:
            attach(clip, -lane)
    return pretty(root, "fcpxml")


def asset_clip(cut, clip, assets, offset, lane):
    r = cut.rate
    element = ET.Element("asset-clip")
    attrs = dict(ref=assets[clip.media.path], offset=r.rational(offset), name=clip.name,
                 start=r.rational(clip.media.tc_start + clip.src_in), duration=r.rational(clip.length))
    if lane is not None:
        attrs["lane"] = str(lane)
    if clip.video:
        attrs["tcFormat"] = cut.tc_format()
        if not clip.audio and clip.media.has_audio:
            attrs["ref"] = assets[(clip.media.path, "video")]
            attrs["srcEnable"] = "video"
    else:
        attrs["audioRole"] = "music"
        if clip.media.has_video:
            attrs["ref"] = assets[(clip.media.path, "audio")]
            attrs["srcEnable"] = "audio"
    for key, value in attrs.items():
        element.set(key, value)
    return element


# --- Final Cut Pro 7 XML (xmeml v5) -----------------------------------------------------------


def rate_el(parent, rate):
    el = sub(parent, "rate")
    sub(el, "timebase", rate.timebase)
    sub(el, "ntsc", "TRUE" if rate.ntsc else "FALSE")
    return el


def timecode_el(parent, cut, frames):
    el = sub(parent, "timecode")
    rate_el(el, cut.rate)
    sub(el, "string", cut.rate.timecode(frames))
    sub(el, "frame", frames)
    sub(el, "displayformat", cut.tc_format())
    return el


def write_xmeml(cut):
    r = cut.rate
    root = ET.Element("xmeml", version="5")
    seq = sub(root, "sequence", id="sequence-1")
    sub(seq, "uuid", hashlib.md5(cut.name.encode("utf-8")).hexdigest())
    sub(seq, "duration", cut.duration)
    rate_el(seq, r)
    sub(seq, "name", cut.name)
    media_el = sub(seq, "media")
    video = sub(media_el, "video")
    vformat = sub(video, "format")
    vchars = sub(vformat, "samplecharacteristics")
    rate_el(vchars, r)
    sub(vchars, "width", cut.width)
    sub(vchars, "height", cut.height)
    sub(vchars, "anamorphic", "FALSE")
    sub(vchars, "pixelaspectratio", "square")
    sub(vchars, "fielddominance", "none")
    audio = sub(media_el, "audio")
    sub(audio, "numOutputChannels", 2)
    aformat = sub(audio, "format")
    achars = sub(aformat, "samplecharacteristics")
    sub(achars, "depth", 16)
    sub(achars, "samplerate", cut.sample_rate)
    timecode_el(seq, cut, cut.tc_start)

    # Plan ids first, so linked clips can point at each other.
    counter = [0]

    def next_id():
        counter[0] += 1
        return "clipitem-%d" % counter[0]

    video_plan = []
    audio_plan = []
    for v_index, track in enumerate(cut.video_tracks, start=1):
        items = [{"clip": c, "id": next_id(), "track": v_index, "index": i + 1, "kind": "video"}
                 for i, c in enumerate(track)]
        video_plan.append(items)
        linked = [it for it in items if it["clip"].audio]
        if linked:
            a_track = len(audio_plan) + 1
            a_items = []
            for i, item in enumerate(linked):
                a_item = {"clip": item["clip"], "id": next_id(), "track": a_track, "index": i + 1,
                          "kind": "audio", "partner": item}
                item["partner"] = a_item
                a_items.append(a_item)
            audio_plan.append(a_items)
    for track in cut.audio_tracks:
        a_track = len(audio_plan) + 1
        audio_plan.append([{"clip": c, "id": next_id(), "track": a_track, "index": i + 1,
                            "kind": "audio"} for i, c in enumerate(track)])

    written_files = set()

    def file_el(parent, media):
        file_id = "file-%d" % media.index
        el = sub(parent, "file", id=file_id)
        if file_id in written_files:
            return
        written_files.add(file_id)
        sub(el, "name", media.name)
        sub(el, "pathurl", file_url(media.path, localhost=True))
        rate_el(el, r)
        sub(el, "duration", media.frames)
        timecode_el(el, cut, media.tc_start)
        fmedia = sub(el, "media")
        if media.has_video:
            fv = sub(fmedia, "video")
            chars = sub(fv, "samplecharacteristics")
            rate_el(chars, r)
            sub(chars, "width", media.width or cut.width)
            sub(chars, "height", media.height or cut.height)
            sub(chars, "anamorphic", "FALSE")
            sub(chars, "pixelaspectratio", "square")
            sub(chars, "fielddominance", "none")
        if media.has_audio:
            fa = sub(fmedia, "audio")
            chars = sub(fa, "samplecharacteristics")
            sub(chars, "depth", 16)
            sub(chars, "samplerate", media.sample_rate)
            sub(fa, "channelcount", media.channels)

    def link_el(parent, item):
        link = sub(parent, "link")
        sub(link, "linkclipref", item["id"])
        sub(link, "mediatype", item["kind"])
        sub(link, "trackindex", item["track"])
        sub(link, "clipindex", item["index"])
        if item["kind"] == "audio":
            sub(link, "groupindex", 1)

    def clipitem(track_el, item):
        clip = item["clip"]
        el = sub(track_el, "clipitem", id=item["id"])
        sub(el, "masterclipid", "masterclip-%d" % clip.media.index)
        sub(el, "name", clip.name)
        sub(el, "enabled", "TRUE")
        sub(el, "duration", clip.media.frames)
        rate_el(el, r)
        sub(el, "start", clip.start)
        sub(el, "end", clip.end)
        sub(el, "in", clip.src_in)
        sub(el, "out", clip.src_out)
        file_el(el, clip.media)
        if item["kind"] == "audio":
            source = sub(el, "sourcetrack")
            sub(source, "mediatype", "audio")
            sub(source, "trackindex", 1)
        partner = item.get("partner")
        if partner:
            pair = [item, partner] if item["kind"] == "video" else [partner, item]
            for linked in pair:
                link_el(el, linked)

    for items in video_plan:
        track_el = sub(video, "track")
        for item in items:
            clipitem(track_el, item)
        sub(track_el, "enabled", "TRUE")
        sub(track_el, "locked", "FALSE")
    for items in audio_plan:
        track_el = ET.SubElement(audio, "track")
        for item in items:
            clipitem(track_el, item)
        sub(track_el, "enabled", "TRUE")
        sub(track_el, "locked", "FALSE")
        sub(track_el, "outputchannelindex", 1)
    return pretty(root, "xmeml")


# --- CMX3600 EDL ------------------------------------------------------------------------------


def write_edl(cut):
    r = cut.rate
    title = re.sub(r"[^\x20-\x7e]", "", cut.name)[:70] or "Rough cut"
    lines = ["TITLE: %s" % title, "FCM: %s" % ("DROP FRAME" if r.drop_frame else "NON-DROP FRAME"), ""]
    for number, clip in enumerate(cut.video_tracks[0], start=1):
        src_in = clip.media.tc_start + clip.src_in
        rec_in = cut.tc_start + clip.start
        channels = "B" if clip.audio else "V"
        lines.append(
            "%03d  %-8s %-5s C        %s %s %s %s"
            % (number, "AX", channels, r.timecode(src_in), r.timecode(src_in + clip.length),
               r.timecode(rec_in), r.timecode(rec_in + clip.length))
        )
        lines.append("* FROM CLIP NAME: %s" % clip.media.name)
        lines.append("* SOURCE FILE: %s" % clip.media.path)
        lines.append("")
    return "\r\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Write a cut list as FCPXML, Premiere XML and EDL.")
    parser.add_argument("cut", help="the cut list, a JSON file")
    parser.add_argument("-o", "--out", required=True,
                        help="output path without extension, such as out/rough-cut")
    parser.add_argument("--formats", default="fcpxml,xml,edl",
                        help="comma-separated: fcpxml, xml, edl (default: all three)")
    args = parser.parse_args(argv)
    try:
        with open(args.cut, encoding="utf-8") as handle:
            data = json.load(handle)
        cut = Cut(data, os.path.dirname(os.path.abspath(args.cut)))
        writers = {"fcpxml": write_fcpxml, "xml": write_xmeml, "edl": write_edl}
        formats = [f.strip() for f in args.formats.split(",") if f.strip()]
        for fmt in formats:
            if fmt not in writers:
                raise CutError("unknown format %r" % fmt)
        out = os.path.abspath(args.out)
        if os.path.splitext(out)[1].lower() in (".fcpxml", ".xml", ".edl"):
            out = os.path.splitext(out)[0]
        sources = {os.path.realpath(m.path) for m in cut.media.values()}
        os.makedirs(os.path.dirname(out), exist_ok=True)
        for fmt in formats:
            target = "%s.%s" % (out, fmt)
            if os.path.realpath(target) in sources:
                raise CutError("refusing to overwrite the source file %s" % target)
            newline = "" if fmt == "edl" else None
            with open(target, "w", encoding="utf-8", newline=newline) as handle:
                handle.write(writers[fmt](cut))
            print(target)
        print(
            "%d clips, %s long at %s fps"
            % (sum(len(t) for t in cut.video_tracks + cut.audio_tracks),
               cut.rate.timecode(cut.duration), cut.rate.label()),
            file=sys.stderr,
        )
    except (CutError, OSError, ValueError) as error:
        print("timeline.py: %s" % error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
