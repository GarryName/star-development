from dataclasses import dataclass
import math


def _validate_volume(value: float, name: str) -> None:
    if type(value) is int:
        valid = 0 <= value <= 1
    elif type(value) is float:
        valid = math.isfinite(value) and 0 <= value <= 1
    else:
        valid = False
    if not valid:
        raise ValueError(f"{name} must be a finite number from 0 to 1")


@dataclass(frozen=True, slots=True)
class AudioSettings:
    frequency: int = 44100
    sample_size: int = -16
    output_channels: int = 2
    buffer_size: int = 512
    mixer_channels: int = 16
    master_volume: float = 1.0
    sound_volume: float = 1.0
    music_volume: float = 1.0
    auto_initialize: bool = False

    def __post_init__(self) -> None:
        if type(self.frequency) is not int or self.frequency < 8000:
            raise ValueError("Audio frequency must be an integer of at least 8000 Hz")
        if type(self.sample_size) is not int or self.sample_size not in (-8, -16, -24, -32, 8, 16, 24, 32):
            raise ValueError("Audio sample_size must be a supported signed or unsigned PCM bit depth")
        if type(self.output_channels) is not int or self.output_channels not in (1, 2):
            raise ValueError("Audio output_channels must be 1 (mono) or 2 (stereo)")
        if type(self.buffer_size) is not int or self.buffer_size < 64:
            raise ValueError("Audio buffer_size must be an integer of at least 64 samples")
        if type(self.mixer_channels) is not int or self.mixer_channels < 1:
            raise ValueError("Audio mixer_channels must be a positive integer")
        for field in ("master_volume", "sound_volume", "music_volume"):
            _validate_volume(getattr(self, field), field)
        if type(self.auto_initialize) is not bool:
            raise TypeError("Audio auto_initialize must be a boolean")
