import math
import os
import random
import time

import objc
from Foundation import NSURL

objc.loadBundle(
    "AVFoundation",
    globals(),
    bundle_path="/System/Library/Frameworks/AVFoundation.framework",
)
AVAudioPlayer = objc.lookUpClass("AVAudioPlayer")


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
    STOP_DELAY = 0.10
    RESUME_WINDOW = 1.2

    def __init__(self, files):
        self.files = files
        self.volume = 1.0
        self.player = None
        self.last_lid = None
        self.last_tick = 0.0
        self.last_move_time = 0.0
        self.pause_time = 0.0
        self.playing = False
        self.last_file = None

    def set_volume(self, volume):
        self.volume = volume
        if self.player:
            self.player.setVolume_(volume)

    def silence(self):
        if self.player and self.playing:
            self.player.pause()
        self.playing = False
        self.player = None
        self.last_lid = None

    def _pick(self):
        pool = [f for f in self.files if f != self.last_file] or self.files
        choice = random.choice(pool)
        self.last_file = choice
        return choice

    def _start_new(self, rate):
        self.player = make_player(self._pick(), self.volume)
        if self.player:
            self.player.setRate_(rate)
            self.player.play()
        self.playing = self.player is not None

    def tick(self, lid):
        if not self.files:
            return
        now = time.time()
        if lid is not None and self.last_lid is not None:
            delta = abs(lid - self.last_lid)
            dt = now - self.last_tick
            if dt > 0 and delta > self.MOVE_THRESH:
                rate = max(0.5, min(2.0, (delta / dt) / 25.0))
                self.last_move_time = now
                if self.playing and self.player.isPlaying():
                    self.player.setRate_(rate)
                elif self.playing:
                    self._start_new(rate)
                elif (
                    self.player
                    and now - self.pause_time < self.RESUME_WINDOW
                    and self.player.currentTime() < self.player.duration() - 0.05
                ):
                    self.player.setRate_(rate)
                    self.player.play()
                    self.playing = True
                else:
                    self._start_new(rate)
        if lid is None:
            return
        self.last_lid = lid
        self.last_tick = now
        if self.playing and now - self.last_move_time > self.STOP_DELAY:
            self.player.pause()
            self.playing = False
            self.pause_time = now
