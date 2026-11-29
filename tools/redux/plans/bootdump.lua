-- Boot, at YM_S seconds (default 50) screenshot + RAM/VRAM dump "now".
local s = tonumber(os.getenv("YM_S") or "50")
return { { frame = s * 60, shot = "now", dump = "now" }, { frame = s * 60 + 1, quit = true } }
