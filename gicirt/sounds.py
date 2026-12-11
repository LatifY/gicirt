import math
import os
import random
import time

from AVFoundation import (
    AVAudioEngine,
    AVAudioFile,
    AVAudioPCMBuffer,
    AVAudioPlayer,
    AVAudioPlayerNode,
    AVAudioPlayerNodeBufferLoops,
)
from Foundation import NSURL


def list_sounds(folder):
    if not os.path.isdir(folder):
        return []
    return sorted(
        os.path.join(folder, name)
        for name in os.listdir(folder)
        if name.lower().endswith(".mp3")
    )


def make_player(path, volume):
    url = NSURL.fileURLWithPath_(path)
    player = AVAudioPlayer.alloc().initWithContentsOfURL_error_(url, None)
    if isinstance(player, tuple):
        player = player[0]
    if player:
        player.setVolume_(volume)
        player.setEnableRate_(True)
        player.prepareToPlay()
    return player


class SlapDetector:
    ALPHA = 0.95
    COOLDOWN = 0.3
    WARMUP = 2.0

    def __init__(self, threshold):
        self.threshold = threshold
        self.reset()

    def reset(self):
        self.prev_raw = [0.0, 0.0, 0.0]
        self.prev_out = [0.0, 0.0, 0.0]
        self.last_hit = 0.0
        self.started = time.time()

    def feed(self, sample):
        raw = list(sample)
        filt = [self.ALPHA * (self.prev_out[i] + raw[i] - self.prev_raw[i]) for i in range(3)]
        self.prev_raw = raw
        self.prev_out = filt
        mag = math.sqrt(sum(v * v for v in filt))
        now = time.time()
        if (
            mag > self.threshold
            and now - self.last_hit > self.COOLDOWN
            and now - self.started > self.WARMUP
        ):
            self.last_hit = now
            return mag
        return None


class SlapPlayer:
    def __init__(self, files):
        self.files = files
        self.volume = 1.0
        self.active = []

    def play(self):
        if not self.files:
            return None
        self.active = [p for p in self.active if p.isPlaying()]
        path = random.choice(self.files)
        player = make_player(path, self.volume)
        if player:
            player.play()
            self.active.append(player)
        return os.path.basename(path)


class CreakEngine:
    MOVE_THRESH = 0.3
    MIN_HOLD = 0.12
    MAX_HOLD = 0.7
    HOLD_FACTOR = 1.3
    DEFAULT_INTERVAL = 0.4
    FADE_IN = 0.03
    FADE_OUT = 0.08
    RESUME_WINDOW = 1.2

    def __init__(self, files):
        self.files = files
        self.volume = 1.0
        self.buffers = {}
        self.last_file = None
        self.last_angle = None
        self.last_change = None
        self.interval = self.DEFAULT_INTERVAL
        self.last_time = None
        self.gain = 0.0
        self.loaded = False
        self.paused_at = None
        self.format = None

        self.engine = AVAudioEngine.alloc().init()
        self.player = AVAudioPlayerNode.alloc().init()
        self.engine.attachNode_(self.player)

    def set_volume(self, volume):
        self.volume = volume
        if self.gain > 0:
            self.gain = min(self.gain, volume)
            self.player.setVolume_(self.gain)

    def silence(self):
        self.player.stop()
        self.gain = 0.0
        self.last_angle = None
        self.last_change = None
        self.loaded = False
        self.paused_at = None

    def _buffer(self, path):
        if path not in self.buffers:
            url = NSURL.fileURLWithPath_(path)
            audio_file, _ = AVAudioFile.alloc().initForReading_error_(url, None)
            if audio_file is None:
                self.buffers[path] = None
            else:
                buffer = AVAudioPCMBuffer.alloc().initWithPCMFormat_frameCapacity_(
                    audio_file.processingFormat(), audio_file.length()
                )
                ok, _ = audio_file.readIntoBuffer_error_(buffer, None)
                self.buffers[path] = buffer if ok else None
        return self.buffers[path]

    def _pick(self):
        pool = [f for f in self.files if f != self.last_file] or self.files
        choice = random.choice(pool)
        self.last_file = choice
        return choice

    def _ensure_running(self):
        if not self.engine.isRunning():
            ok, _ = self.engine.startAndReturnError_(None)
            return bool(ok)
        return True

    def _start_new(self):
        buffer = self._buffer(self._pick())
        if buffer is None:
            return False
        self.player.stop()
        if self.format is None or not self.format.isEqual_(buffer.format()):
            self.format = buffer.format()
            self.engine.connect_to_format_(self.player, self.engine.mainMixerNode(), self.format)
        if not self._ensure_running():
            return False
        self.player.scheduleBuffer_atTime_options_completionHandler_(
            buffer, None, AVAudioPlayerNodeBufferLoops, None
        )
        self.loaded = True
        return True

    def _track(self, now, lid):
        if lid is None:
            return
        if self.last_angle is None:
            self.last_angle = lid
            return
        if abs(lid - self.last_angle) <= self.MOVE_THRESH:
            return
        if self.last_change is not None and now - self.last_change < 1.0:
            self.interval = now - self.last_change
        else:
            self.interval = self.DEFAULT_INTERVAL
        self.last_angle = lid
        self.last_change = now

    def _set_gain(self, gain):
        if gain != self.gain:
            self.gain = gain
            self.player.setVolume_(gain)

    def tick(self, lid):
        if not self.files:
            return
        now = time.monotonic()
        dt = 0.01 if self.last_time is None else min(0.1, now - self.last_time)
        self.last_time = now

        self._track(now, lid)
        hold = max(self.MIN_HOLD, min(self.MAX_HOLD, self.interval * self.HOLD_FACTOR))
        moving = self.last_change is not None and now - self.last_change < hold

        if moving:
            if not self.player.isPlaying():
                resume = self.loaded and self.paused_at is not None and now - self.paused_at < self.RESUME_WINDOW
                if not resume:
                    self._set_gain(0.0)
                    if not self._start_new():
                        return
                elif not self._ensure_running():
                    return
                self.player.play()
                self.paused_at = None
            self._set_gain(min(self.volume, self.gain + self.volume * dt / self.FADE_IN))
            return

        if self.player.isPlaying():
            self._set_gain(max(0.0, self.gain - self.volume * dt / self.FADE_OUT))
            if self.gain <= 0.0:
                self.player.pause()
                self.paused_at = now
        elif self.paused_at is not None and now - self.paused_at > self.RESUME_WINDOW:
            self.player.stop()
            self.loaded = False
            self.paused_at = None
            self.engine.pause()
