# make deps   fetch ST and Arm headers      make test   host tests
# make        build openswitch82.bin        make flash  USB DFU (hold SELECT while plugging in)
CROSS ?= arm-none-eabi-
DEVICE ?= deps/cmsis_device_f0
CMSIS ?= deps/cmsis_core/CMSIS/Core
FLAGS = -std=c11 -Os -g -Wall -Wextra -Wconversion -Wno-sign-conversion -ffunction-sections -fdata-sections
ARM = -mcpu=cortex-m0 -mthumb -DSTM32F072xB -isystem $(DEVICE)/Include -isystem $(CMSIS)/Include
SRC = src/main.c src/logic.c src/startup.c

build/openswitch82.bin: build/openswitch82.elf
	$(CROSS)objcopy -O binary $< $@
	$(CROSS)size $<
build/openswitch82.elf: $(SRC) src/logic.h stm32f072cb.ld
	mkdir -p build
	$(CROSS)gcc $(ARM) $(FLAGS) $(SRC) -T stm32f072cb.ld -nostartfiles --specs=nano.specs --specs=nosys.specs -Wl,--gc-sections,-Map=build/openswitch82.map -o $@

test:
	mkdir -p build
	cc -std=c11 -Wall -Wextra -fsanitize=address,undefined src/logic.c test/test_logic.c -o build/test_logic
	./build/test_logic
deps:
	git clone --depth 1 https://github.com/STMicroelectronics/cmsis_device_f0 deps/cmsis_device_f0
	git clone --depth 1 https://github.com/STMicroelectronics/cmsis_core deps/cmsis_core
flash: build/openswitch82.bin
	dfu-util -a 0 -s 0x08000000:leave -D $<
clean:
	rm -rf build
.PHONY: test deps flash clean
