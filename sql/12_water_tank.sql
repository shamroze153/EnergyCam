-- EnergyCam: the water tank's readings (water_tank.py, 9 Dec 2026).
-- Run ONCE as the Supabase project owner (SQL Editor), only when Shamroze
-- decides the tank goes on the hosted page. Safe to run again.
--
-- Until then the loop keeps the readings on the laptop (tank/<date>.csv,
-- tank/latest.json) and only the laptop's page shows the tank. Nothing
-- writes to this table yet: water_tank.py gets a writer after it exists.
--
-- One row a minute: ~1,440 rows / ~60 KB a day.

CREATE TABLE IF NOT EXISTS public.tank_readings (
    taken_at   TIMESTAMPTZ NOT NULL,
    tank       TEXT        NOT NULL,          -- the board's name
    status     TEXT        NOT NULL,          -- ok / no_echo / offline
    pct        SMALLINT,                      -- NULL unless status = ok
    water_cm   REAL,
    dist_cm    REAL,
    PRIMARY KEY (tank, taken_at)
);

ALTER TABLE public.tank_readings ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.tank_readings FROM PUBLIC, anon, authenticated;

-- Narrow, as every other table: the camera machine adds rows and reads back
-- nothing (no UPDATE, no DELETE); the hosted dashboard reads, never writes.
GRANT INSERT ON public.tank_readings TO energycam_app;
GRANT SELECT ON public.tank_readings TO energycam_dashboard;

DROP POLICY IF EXISTS app_insert_tank ON public.tank_readings;
DROP POLICY IF EXISTS dash_read_tank  ON public.tank_readings;
CREATE POLICY app_insert_tank ON public.tank_readings
    FOR INSERT TO energycam_app WITH CHECK (true);
CREATE POLICY dash_read_tank  ON public.tank_readings
    FOR SELECT TO energycam_dashboard USING (true);

-- To check:
--   SELECT * FROM public.tank_readings ORDER BY taken_at DESC LIMIT 5;
