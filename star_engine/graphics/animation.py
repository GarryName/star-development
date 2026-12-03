from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TypeAlias

from star_engine.errors import EngineError
from star_engine.graphics.sprite_sheet import SpriteSheet

FrameCoordinate: TypeAlias = tuple[int, int]
FrameReference: TypeAlias = int | FrameCoordinate


def _positive_number(value: int | float, name: str) -> float:
    if type(value) not in (int, float):
        raise ValueError(f"{name} must be a finite positive number")
    try:
        converted = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} must be a finite positive number") from exc
    if not math.isfinite(converted) or converted <= 0:
        raise ValueError(f"{name} must be a finite positive number")
    return converted


@dataclass(frozen=True, slots=True)
class AnimationFrame:
    """A sprite-sheet frame reference with an optional per-frame duration."""

    frame: FrameReference
    duration: float | None = None

    def __post_init__(self) -> None:
        frame = self.frame
        if type(frame) is int:
            if frame < 0:
                raise ValueError("Animation frame index must be non-negative")
        elif not isinstance(frame, tuple) or len(frame) != 2 or any(
            type(value) is not int for value in frame
        ):
            raise TypeError("frame must be a non-negative index or (column, row) tuple")
        elif any(value < 0 for value in frame):
            raise ValueError("Animation frame coordinates must be non-negative")
        if self.duration is not None:
            object.__setattr__(self, "duration", _positive_number(self.duration, "duration"))


FrameDefinition: TypeAlias = AnimationFrame | FrameReference


@dataclass(frozen=True, slots=True)
class AnimationClip:
    """Immutable animation timing and frame definitions."""

    name: str
    frames: tuple[AnimationFrame, ...] | list[FrameDefinition]
    frame_duration: float = 0.1
    loop: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Animation clip name must be a non-empty string")
        if type(self.loop) is not bool:
            raise TypeError("loop must be a boolean")
        object.__setattr__(
            self,
            "frame_duration",
            _positive_number(self.frame_duration, "frame_duration"),
        )
        if not isinstance(self.frames, (tuple, list)) or not self.frames:
            raise ValueError("Animation clip must contain at least one frame")
        normalized = tuple(
            frame if isinstance(frame, AnimationFrame) else AnimationFrame(frame)
            for frame in self.frames
        )
        object.__setattr__(self, "frames", normalized)

    def duration_for(self, index: int) -> float:
        frame = self.frames[index]
        return frame.duration if frame.duration is not None else self.frame_duration


class AnimationPlayer:
    """Time-based playback controller for one sprite sheet and named clips."""

    def __init__(
        self,
        sprite_sheet: SpriteSheet,
        clips: tuple[AnimationClip, ...] | list[AnimationClip] = (),
        *,
        speed: int | float = 1.0,
        max_delta_time: int | float = 0.1,
    ) -> None:
        if not isinstance(sprite_sheet, SpriteSheet):
            raise TypeError("sprite_sheet must be a SpriteSheet")
        self.sprite_sheet = sprite_sheet
        self._clips: dict[str, AnimationClip] = {}
        self._speed = _positive_number(speed, "speed")
        self._max_delta_time = _positive_number(max_delta_time, "max_delta_time")
        self._clip: AnimationClip | None = None
        self._frame_index = 0
        self._elapsed_in_clip = 0.0
        self._playing = False
        self._paused = False
        self._finished = False
        for clip in clips:
            self.add_clip(clip)

    @property
    def clips(self) -> tuple[AnimationClip, ...]:
        return tuple(self._clips.values())

    @property
    def current_clip(self) -> AnimationClip | None:
        return self._clip

    @property
    def current_animation(self) -> str | None:
        return None if self._clip is None else self._clip.name

    @property
    def frame_index(self) -> int:
        return self._frame_index

    @property
    def current_frame(self):
        if self._clip is None:
            return None
        return self._resolve_frame(self._clip.frames[self._frame_index].frame)

    @property
    def is_playing(self) -> bool:
        return self._playing and not self._paused

    @property
    def is_paused(self) -> bool:
        return self._paused

    @property
    def is_finished(self) -> bool:
        return self._finished

    @property
    def speed(self) -> float:
        return self._speed

    @speed.setter
    def speed(self, value: int | float) -> None:
        self._speed = _positive_number(value, "speed")

    @property
    def max_delta_time(self) -> float:
        return self._max_delta_time

    @max_delta_time.setter
    def max_delta_time(self, value: int | float) -> None:
        self._max_delta_time = _positive_number(value, "max_delta_time")

    def add_clip(self, clip: AnimationClip) -> None:
        if not isinstance(clip, AnimationClip):
            raise TypeError("clip must be an AnimationClip")
        if clip.name in self._clips:
            raise EngineError(f"Animation clip {clip.name!r} already exists")
        for frame in clip.frames:
            self._resolve_frame(frame.frame)
        self._clips[clip.name] = clip

    def remove_clip(self, name: str) -> bool:
        if not isinstance(name, str):
            raise TypeError("Animation name must be a string")
        if self._clip is not None and self._clip.name == name:
            self.stop()
            self._clip = None
        return self._clips.pop(name, None) is not None

    def play(self, name: str, *, restart: bool = False) -> None:
        if not isinstance(name, str):
            raise TypeError("Animation name must be a string")
        if type(restart) is not bool:
            raise TypeError("restart must be a boolean")
        clip = self._clips.get(name)
        if clip is None:
            raise EngineError(f"Unknown animation clip {name!r}")
        if self._clip is clip and not restart and self._playing and not self._finished:
            return
        self._clip = clip
        self._frame_index = 0
        self._elapsed_in_clip = 0.0
        self._playing = True
        self._paused = False
        self._finished = False

    def pause(self) -> None:
        if self._playing:
            self._paused = True

    def resume(self) -> None:
        if self._playing and self._paused:
            self._paused = False

    def stop(self) -> None:
        self._playing = False
        self._paused = False
        self._finished = False
        self._frame_index = 0
        self._elapsed_in_clip = 0.0

    def reset(self) -> None:
        self._frame_index = 0
        self._elapsed_in_clip = 0.0
        self._finished = False

    def update(self, delta_time: int | float) -> None:
        elapsed = self._validate_delta(delta_time)
        if not self.is_playing or self._clip is None or elapsed == 0:
            return

        clip = self._clip
        advance = min(elapsed, self.max_delta_time) * self.speed
        total_duration = sum(clip.duration_for(index) for index in range(len(clip.frames)))
        position = self._elapsed_in_clip + advance
        if clip.loop:
            position %= total_duration
        elif position >= total_duration:
            position = total_duration
            self._finished = True
            self._playing = False
        self._elapsed_in_clip = position
        self._frame_index = self._frame_at_position(clip, position)

    def _frame_at_position(self, clip: AnimationClip, position: float) -> int:
        if position >= sum(clip.duration_for(index) for index in range(len(clip.frames))):
            return len(clip.frames) - 1
        elapsed = 0.0
        for index in range(len(clip.frames)):
            elapsed += clip.duration_for(index)
            if position < elapsed:
                return index
        return len(clip.frames) - 1

    def _resolve_frame(self, reference: FrameReference):
        if type(reference) is int:
            return self.sprite_sheet.get_frame_by_index(reference)
        return self.sprite_sheet.get_frame(reference[0], reference[1])

    @staticmethod
    def _validate_delta(value: int | float) -> float:
        if type(value) not in (int, float):
            raise ValueError("delta_time must be a finite non-negative number")
        try:
            elapsed = float(value)
        except OverflowError as exc:
            raise ValueError("delta_time must be a finite non-negative number") from exc
        if not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("delta_time must be a finite non-negative number")
        return elapsed
