"""Optional Pygame CE-backed audio subsystem for STAR Engine."""

from .audio_channel import AudioChannel, spatial_audio
from .audio_group import AudioGroup
from .audio_manager import AudioEvent, AudioManager
from .audio_settings import AudioSettings
from .audio_source import AudioListener, AudioSource
from .errors import AudioError
from .music import Music
from .sound import Sound

__all__ = [
    "AudioChannel",
    "AudioError",
    "AudioEvent",
    "AudioGroup",
    "AudioListener",
    "AudioManager",
    "AudioSettings",
    "AudioSource",
    "Music",
    "Sound",
    "spatial_audio",
]
