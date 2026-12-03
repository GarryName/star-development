# STAR Engine Audio

STAR Engine V0.6 provides optional Pygame CE mixer audio. It uses no new
runtime dependency: install the existing `engine` extra for Pygame CE. STAR
Language alone remains independent of the engine and audio backend.

```powershell
python -m pip install -e ".[engine]"
```

## Initialization and assets

`Engine` owns `engine.audio` (also available as `engine.audio_manager`). Audio
is lazy by default, so existing engine projects do not open an audio device
unless audio is requested. Call `engine.audio.initialize()` explicitly or set
`AudioSettings(auto_initialize=True)` to require audio during engine startup.
An unavailable device raises `AudioError`; it is not silently treated as a
successful initialization. `Engine.close()` unloads audio resources and shuts
down a mixer initialized by STAR.

```python
from star_engine import AudioSettings, Engine, EngineSettings

with Engine(
    EngineSettings(audio=AudioSettings(auto_initialize=True)),
    project_root="my_game",
    asset_directory="assets",
) as engine:
    sound = engine.audio.load_sound("effects/pickup.wav")
    channel = sound.play()
```

Audio paths are relative to the same configured asset root as images. Absolute
paths, paths that traverse or resolve outside the asset root, missing files,
and unsupported extensions are rejected. Sound effects are decoded through a
closed file handle and cached as mixer resources. `Sound.unload()` and
`AudioManager.unload_all()` release cached effects. Supported common file
extensions are WAV, OGG, MP3 and FLAC, subject to the codecs included in the
active SDL_mixer/Pygame build. Decode and device errors raise `AudioError`.

The default mixer configuration is 44.1 kHz, signed 16-bit stereo, a 512-sample
buffer, and 16 mixer channels. `AudioSettings` can configure these values and
initial master, sound-effect, and music volumes. Volumes are normalized from
0.0 (silent) to 1.0 (full).

## Sound effects, channels and groups

```python
effects = engine.audio.create_group("effects")
pickup = engine.audio.load_sound("effects/pickup.wav")
pickup.group = effects
pickup.volume = 0.8
channel = pickup.play(priority=2, fade_ms=30)

engine.audio.master_volume = 0.75
engine.audio.sound_volume = 0.9
effects.volume = 0.5
effects.mute()
effects.unmute()
```

Repeated `load_sound()` calls for the same resolved path return the same
`Sound`. `play()` returns an `AudioChannel`, or `None` when all channels are
occupied by equal/higher-priority playback. A higher-priority request reuses
the lowest-priority channel; a lower/equal request cannot interrupt it. An
explicit channel can be selected by index or `AudioChannel` handle. Set
`sound.prevent_overlap = True` or pass `prevent_overlap=True` to suppress
duplicate concurrent playback. Channels expose playback state, stop/fadeout,
priority, index, and their STAR `Sound` handle, never the Pygame channel.

Changing master, effects, per-sound, or group volume updates active effect
channels. Groups own shared volume and mute state; separate groups can be used
for UI, ambience, dialogue, and gameplay effects.

## Streaming music and fades

Long tracks use Pygame's streaming music interface; `Music` caches only its
project-confined path/metadata, not a decoded copy of the complete track.

```python
music = engine.audio.load_music("music/ambient.ogg")
music.volume = 0.7
music.play(loops=-1, fade_ms=800)
music.pause()
music.resume()
music.fadeout(1000)

next_track = engine.audio.load_music("music/combat.ogg")
engine.audio.transition_music(next_track, fade_ms=700, fade_in_ms=700)
```

`transition_music()` fades the current stream out, then starts the next with
its own optional fade-in; SDL_mixer's single streaming music slot does not play
two music files simultaneously. `Music.is_playing` and `Music.is_paused` expose
state. `Music.stop()` stops
immediately by default; `Music.stop(fade_ms=...)` fades out and completes when
`AudioManager.update()` runs (automatically from the engine loop). A completed
or stopped track must be inactive before `Music.unload()`.

`AudioManager.master_volume`, `sound_volume`, and `music_volume` independently
control the corresponding buses. A track's own `volume` combines with master
and music bus volume.

## Positional audio and component lifecycle

2D positional audio is optional. Coordinates use the engine's pixel-space
`Vector2`. The listener can be moved directly or attached to a game object:

```python
from star_engine import AudioListener, AudioSource

listener.add_component(AudioListener(engine.audio))
source.add_component(
    AudioSource(
        engine.audio,
        "effects/shot.wav",
        spatial=True,
        max_distance=700,
        priority=4,
    )
)
```

Attenuation decreases linearly to zero at `max_distance`; stereo panning follows
the source's horizontal displacement. `AudioSource` updates the source position
while playing. It supports play-on-start, looping, volume, groups, priority,
explicit stop, and configurable stop-on-object-destroy/scene-unload. A scene
reload restarts sources configured with `play_on_start`.

`spatial_audio(source, listener, max_distance)` returns normalized attenuation
and `(left_gain, right_gain)` for custom spatialization. It is intentionally
separate from ordinary non-positional playback.

## Controlled audio events

Subscribe by event name to receive immutable `AudioEvent` records containing
`kind`, the project-resolved resource path (when applicable), and mixer channel
index (for sound effects):

```python
def on_audio(event):
    print(event.kind, event.resource, event.channel)

engine.audio.subscribe("sound_started", on_audio)
engine.audio.subscribe("sound_finished", on_audio)
engine.audio.subscribe("music_started", on_audio)
engine.audio.unsubscribe("sound_started", on_audio)
```

Events include sound started/finished/stopped and music started/finished/
stopped/paused/resumed. Finish events are polled from the engine loop.
Callbacks run synchronously; callback exceptions propagate to the caller.

## Showcase and included assets

Run the interactive showcase:

```powershell
python examples\engine\audio_showcase.py
```

Controls: `1` and `2` play effects, `3` plays a positional pulse, `T` transitions
music with sequential fades, `F` fades music out/in, `M` mutes all audio, `G`
mutes the effects group, and Up/Down changes master volume. Move the mouse to move the listener. The
included WAV loops and effects were synthesized specifically for the showcase
and are released under CC0 1.0; see
[`examples/engine/audio_assets/LICENSE.txt`](../examples/engine/audio_assets/LICENSE.txt).

For a headless backend diagnostic, use `star-engine audio-check`. Automated
tests set `SDL_AUDIODRIVER=dummy`; no speakers or audio device are required.
