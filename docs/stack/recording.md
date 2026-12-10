# Recording and maps

## Bags

```bash
record_all <name>          # every topic of the stack, raw images
record_compressed <name>   # the same with compressed images
record_sensors <name>      # sensors only (for offline reprocessing), compressed images
record_calib <profile> <name>   # calibration recordings: imu_static, mag, floor, motion, camera
```

Any extra `--ros-args` can follow the name. Bags go to `bags/<YYYYmmdd_HHMMSS>_<name>` (calibration:
`..._calib_<profile>_<name>`), in MCAP.

| Profile | Topics | Storage |
|---|---|---|
| `record_all`, `record_compressed` | 158 | `fastwrite`, 1 GiB cache |
| `record_sensors` | 95 | `fastwrite`, 1 GiB cache |
| `calib_*` | a few each | indexed (no fastwrite) |

- **The topic lists are explicit** (`docker/utils/recording/*.yaml`): a new topic is recorded only once it's
  added there, with the `# Topics: N` header updated.
- **Experiments are added automatically.** `record_all`, `record_compressed` and `record_sensors` also record
  every topic listed in the manifest of each built [experiment](experiments.md), and they write
  `<bag>.experiments.yaml` next to the bag (which commit of each experiment was built). Their `best_effort:`
  topics join the QoS overrides.
- **Unrecorded topics are reported.** Every `record_*` runs `jo_exp audit` once. It warns about each published
  topic that is in none of the three `record_*` profiles, no experiment manifest, and not in
  `docker/utils/recording/not_recorded.yaml` (topics left out on purpose, each with a reason).
- `qos_overrides.yaml` makes the heavy topics best-effort for the recorder, so a slow disk drops bag messages
  instead of throttling GLIM or Nav2.
- All profiles include the 14 `/testudo/*` topics.
- Start recordings **after** the NTRIP client has connected (it logs its password at connect).

`extract_videos <bag>` writes one mp4 per camera stream (raw preferred, else compressed; RVL depth decoded).

## GLIM maps

```bash
save_map <name>
```

- **GLIM running:** calls `/glim_ros/save_map` (GLIM's dump, `map.pcd`, `map.pgm` + `map.yaml` for the Nav2 map
  server, `map_anchor.txt`), waits until the save is done, and moves it to `/saved_maps/<timestamp>_<name>`.
  SLAM keeps running.
- **GLIM stopped:** copies the dump GLIM wrote at shutdown, `/saved_maps/glim_last_run` (the last run only:
  cleared at every GLIM start), named after the dump's time.

`offline_viewer` opens a GLIM dump.

## Visual SLAM maps

With `vslam:=true`, RTAB-Map writes `/saved_maps/*_rtabmap/rtabmap.db`.

```bash
export_vslam [--rgbd] [--voxel M] [--decimation N] [db]   # coloured .ply (latest db by default)
open_vslam [db]                                           # opens it in RTAB-Map's databaseViewer
```

`--rgbd` builds the cloud from the D456 depth images instead of the stored clouds.
