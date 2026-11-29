-- From any state (or a boot): wait YM_T0 seconds (default 1), then press YM_KEYS (comma-separated) one every YM_GAP
-- seconds (default 2), a screenshot just before each press and at the end; state "end" at the end.
-- A key "WAIT" presses nothing. For boot runs use YM_T0=45 (title menu up).
local t0 = tonumber(os.getenv("YM_T0") or "1")
local gap = tonumber(os.getenv("YM_GAP") or "2")
local p = {}
local f = t0 * 60
local i = 0
for k in string.gmatch(os.getenv("YM_KEYS") or "", "[^,]+") do
    i = i + 1
    p[#p + 1] = { frame = f - 2, shot = string.format("k%02d", i) }
    if k ~= "WAIT" then p[#p + 1] = { frame = f, press = k } end
    f = f + gap * 60
end
p[#p + 1] = { frame = f, shot = "end", state = "end", dump = os.getenv("YM_DUMP") and "end" or nil }
p[#p + 1] = { frame = f + 1, quit = true }
return p
