
import microcotb as cocotb
from microcotb.clock import Clock
from microcotb.triggers import RisingEdge, FallingEdge, ClockCycles
import random
from encoder import Encoder

clocks_per_phase = 10

async def reset(dut):
    dut.enc0_a.value = 0
    dut.enc0_b.value = 0
    dut.enc1_a.value = 0
    dut.enc1_b.value = 0
    dut.enc2_a.value = 0
    dut.enc2_b.value = 0
    dut.rst_n.value   = 0

    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1;
    await ClockCycles(dut.clk, 5) # how long to wait for the debouncers to clear

async def run_encoder_test(dut, encoder, max_count):
    for i in range(clocks_per_phase * 2 * max_count):
        await encoder.update(1)

    # let noisy transition finish, otherwise can get an extra count
    for i in range(10):
        await encoder.update(0)

    assert(dut.debug_enc.value == max_count)

@cocotb.test()
async def test_all(dut):
    clock = Clock(dut.clk, 10, units="us")
    encoder0 = Encoder(dut.clk, dut.enc0_a, dut.enc0_b, clocks_per_phase = clocks_per_phase, noise_cycles = clocks_per_phase / 4)
    encoder1 = Encoder(dut.clk, dut.enc1_a, dut.enc1_b, clocks_per_phase = clocks_per_phase, noise_cycles = clocks_per_phase / 4)
    encoder2 = Encoder(dut.clk, dut.enc2_a, dut.enc2_b, clocks_per_phase = clocks_per_phase, noise_cycles = clocks_per_phase / 4)

    cocotb.start_soon(clock.start())

    await reset(dut)

    # pwm should all be low at start
    assert dut.pwm0_out.value == 0
    assert dut.pwm1_out.value == 0
    assert dut.pwm2_out.value == 0

    # do 3 ramps for each encoder 
    max_count = 255
    dut.debug_mode.value = 0
    await run_encoder_test(dut, encoder0,  max_count)
    dut.debug_mode.value = 1
    await run_encoder_test(dut, encoder1,  max_count)
    dut.debug_mode.value = 2
    await run_encoder_test(dut, encoder2,  max_count)

    # sync to pwm
    await RisingEdge(dut.pwm0_out)
    await FallingEdge(dut.clk)
    # pwm should all be on for max_count 
    for i in range(max_count): 
        assert dut.pwm0_out.value == 1
        assert dut.pwm1_out.value == 1
        assert dut.pwm2_out.value == 1
        await ClockCycles(dut.clk, 1)

def main():
    import ttboard.cocotb.dut
    from ttboard.demoboard import DemoBoard
    tt = DemoBoard.get()

    tt.shuttle[76].enable()

    class DUT (ttboard.cocotb.dut.DUT):
        def __init__(self):
            super().__init__("rgb_mixer")
            self.debug_enc = self.uio_out
            self.debug_mode = self.new_slice_attribute(self.ui_in,7,6)
            self.enc2_b = self.new_bit_attribute(self.ui_in,5)
            self.enc2_a = self.new_bit_attribute(self.ui_in,4)
            self.enc1_b = self.new_bit_attribute(self.ui_in,3)
            self.enc1_a = self.new_bit_attribute(self.ui_in,2)
            self.enc0_b = self.new_bit_attribute(self.ui_in,1)
            self.enc0_a = self.new_bit_attribute(self.ui_in,0)
            
            self.pwm0_out = self.new_bit_attribute(self.uo_out,0)
            self.pwm1_out = self.new_bit_attribute(self.uo_out,1)
            self.pwm2_out = self.new_bit_attribute(self.uo_out,2)

    dut = DUT() 
    runner = cocotb.get_runner()
    runner.test(dut)
