-- Play movie YM_MOVIE (file number in this disc's table, NOTES.md) with YM_FRAMES frames instead of the boot
-- movies: the movie number/length ($gp+0x278 / +0x27C, $gp = $801810F4; Game 3) are overwritten from YM_F0 to YM_F1
-- (frames), so the first movie that starts in that window plays ours. Screenshots every YM_EVERY frames from
-- YM_S0 for YM_SECS seconds.
local mv = tonumber(os.getenv("YM_MOVIE") or "37")
local fr = tonumber(os.getenv("YM_FRAMES") or "579")
local f0 = tonumber(os.getenv("YM_F0") or "600")
local f1 = tonumber(os.getenv("YM_F1") or "2400")
local s0 = tonumber(os.getenv("YM_S0") or "1500")
local secs = tonumber(os.getenv("YM_SECS") or "60")
local every = tonumber(os.getenv("YM_EVERY") or "10")
local p = {}
for f = f0, f1, 2 do
    p[#p + 1] = { frame = f, poke = 0x8018136C, value = mv, size = 4 }
    p[#p + 1] = { frame = f, poke = 0x80181370, value = fr, size = 2 }
end
for f = s0, s0 + secs * 60, every do p[#p + 1] = { frame = f, shot = string.format("v%05d", f) } end
p[#p + 1] = { frame = s0 + secs * 60 + 1, quit = true }
return p
