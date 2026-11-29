-- Break on YM_ADDR (exec) from second YM_AT for YM_BPMAX hits, quit at YM_AT + 5 s. Needs -interpreter -debugger.
local at = tonumber(os.getenv("YM_AT") or "60") * 60
return { { frame = at, bp = tonumber(os.getenv("YM_ADDR")), max = tonumber(os.getenv("YM_BPMAX") or "60") },
         { frame = at + 60, shot = "x" }, { frame = at + 300, quit = true } }
