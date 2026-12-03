from dataclasses import dataclass, field

from star_engine.audio.audio_settings import AudioSettings


Color = tuple[int, int, int] | tuple[int, int, int, int]


def _validate_color(color: Color, name: str) -> None:
    if not isinstance(color, tuple) or len(color) not in (3, 4):
        raise ValueError(f"{name} must be an RGB or RGBA tuple")
    if any(type(channel) is not int or not 0 <= channel <= 255 for channel in color):
        raise ValueError(f"{name} channels must be integers from 0 to 255")


@dataclass(frozen=True, slots=True)
class EngineSettings:
    width: int = 800
    height: int = 600
    title: str = "STAR Engine"
    target_fps: int = 60
    background: Color = (24, 28, 38)
    audio: AudioSettings = field(default_factory=AudioSettings)

    def __post_init__(self) -> None:
        if type(self.width) is not int or self.width < 1:
            raise ValueError("Window width must be a positive integer")
        if type(self.height) is not int or self.height < 1:
            raise ValueError("Window height must be a positive integer")
        if type(self.target_fps) is not int or not 1 <= self.target_fps <= 1000:
            raise ValueError("Target FPS must be an integer from 1 to 1000")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("Window title must be a non-empty string")
        if not all(character.isprintable() or character in "\t\n\r" for character in self.title):
            raise ValueError("Window title contains unsupported control characters")
        _validate_color(self.background, "Background color")
        if not isinstance(self.audio, AudioSettings):
            raise TypeError("audio must be an AudioSettings instance")
