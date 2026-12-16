Version 4
SymbolType BLOCK
RECTANGLE Normal -32 -48 32 48
LINE Normal -16 -16 16 16
LINE Normal -16 16 16 -16
TEXT 0 -32 Center 1 +
TEXT 0 32 Center 1 -
TEXT -28 -12 Left 1 sun
WINDOW 0 40 -24 Left 2
WINDOW 3 40 0 Left 2
WINDOW 39 40 24 Left 2
SYMATTR Prefix X
SYMATTR Value PANEL
SYMATTR Description 6V 1.5W solar panel, single-diode model (solar_models.lib). G = light level (1 V = full sun). Param TC = cell temperature
PIN 0 -48 NONE 8
PINATTR PinName P
PINATTR SpiceOrder 1
PIN 0 48 NONE 8
PINATTR PinName N
PINATTR SpiceOrder 2
PIN -32 0 NONE 8
PINATTR PinName G
PINATTR SpiceOrder 3
