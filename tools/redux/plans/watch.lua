-- From a save state: no input, a screenshot every YM_EVERY seconds (default 3) for YM_SECS seconds (default 180).
-- YM_PRESS = button pressed once every YM_PEVERY seconds (optional).
local secs = tonumber(os.getenv("YM_SECS") or "180")
local every = tonumber(os.getenv("YM_EVERY") or "3")
local p = {}
for s = every, secs, every do
    p[#p + 1] = { frame = s * 60, shot = string.format("w%04d", s) }
    if s % 30 == 0 then p[#p + 1] = { frame = s * 60 + 1, state = string.format("w%04d", s) } end
end
if os.getenv("YM_PRESS") then
    local pe = tonumber(os.getenv("YM_PEVERY") or "10")
    for s = pe, secs, pe do p[#p + 1] = { frame = s * 60 + 30, press = os.getenv("YM_PRESS") } end
end
p[#p + 1] = { frame = secs * 60 + 2, quit = true }
return p
