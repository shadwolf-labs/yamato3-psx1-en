-- From a state: memory-read breakpoint at YM_ADDR (hex), press YM_PRESS at 2 s, run YM_SECS seconds.
local a = tonumber(os.getenv("YM_ADDR"), 16)
local secs = tonumber(os.getenv("YM_SECS") or "6")
return {
    { frame = 1, bp = a, kind = os.getenv("YM_KIND") or "Read", width = 2, max = 20 },
    { frame = 2, peek = a - 0x94, len = 24 },
    { frame = 120, press = os.getenv("YM_PRESS") or "CIRCLE" },
    { frame = 120 + 30, shot = "after" },
    { frame = secs * 60, quit = true },
}
