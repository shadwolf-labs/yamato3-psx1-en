-- From a save state: wait YM_T (frames, default 60), then screenshot + RAM/VRAM dump "now".
local t = tonumber(os.getenv("YM_T") or "60")
return { { frame = t, shot = "now", dump = "now" }, { frame = t + 1, quit = true } }
