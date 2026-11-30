# Getting started

Three steps, each on its own page:

1. **[Install the robot PC](install.md)**: host settings, Docker, the repository, the image. Once per PC.
2. **[First bringup](first-run.md)**: start the sensors, check that every topic arrives, look at the data.
3. **[A field session](field-session.md)**: the full sequence for a mission, from power-on to copying the
   bags off the robot.

Everything runs in one Docker container, `jo-zotac`, on the robot PC. You work in shells inside it:

```bash
docker compose up -d                       # start the container (once per boot)
docker compose exec jo-zotac bash          # a shell inside; aliases are loaded
```

The shell prompt is magenta and tagged `[jo-zotac]`, so a container shell can't be mistaken for the host's.

!!! tip "The commands you'll use most"
    `sensors`, `full_navigation`, `full_gps_navigation`, `bunker_only`, `diagnostics`, `record_all <name>`,
    `heading_align 5`, `save_map <name>`. All of them are described in
    [Commands and aliases](../reference/commands.md).
