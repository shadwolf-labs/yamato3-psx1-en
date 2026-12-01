# Note for Game 2 (Saraba): five battle voice clips that can have subtitles

Game 3's battle voices are the same recordings (V_STR). Of the clips with no subtitle in both games, Game 3
transcribed these with Whisper (large-v2, large-v3, and large-v3 with a battle-word prompt) and kept only lines
where the two unprompted passes agree. Game 2 keys below were found by matching the clips' bytes in Game 2's
disc 1 V_STR.DAT (check discs 2-3 use the same sectors).

| Game 2 key | Game 3 key | Whisper (Japanese) | English (Game 3) | Length |
|---|---|---|---|---|
| V:3502 | V:3183 | 真後ろよ！ | Right behind us! | 1.9 s |
| V:12338 | V:11407 | 撃ち方始め (heard お撃ち開始) | Commence firing! | 2.2 s |
| V:12438 | V:11507 | 発射！ | Fire! | 2.0 s |
| V:12451 | V:11520 | 応撃せよ / 撃て | Return fire! | 2.1 s |
| V:469 | V:469 | 微速前進 (heard 味噌クゼンシン) | Ahead slow! | 2.2 s |

Left without in Game 3: Game 2 V:12215 (Game 3 V:11284) and Game 2 V:11993 (Game 3 V:11062) - the user listened: a yell and a sneeze, no speech.
The other 8 empty clips are screams. Format in voices_v.json: [["0:00.0", "0:01.9", "Right behind us!"]].
