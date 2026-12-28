# Generated from the Black Pill V2.0 netlist. Do not edit by hand.
MAX_G = 2500
AXES = (
    ('Z', 'A1', 'B12', 'A8'),
    ('X1', 'A2', 'B13', 'A9'),
    ('X2', 'A3', 'B14', 'A10'),
    ('D', 'A6', 'B15', 'B10'),
    ('CX', 'A7', 'B0', 'B5'),
    ('CY', 'B6', 'B1', 'B7'),
)
FEET = ('B3','B4','A15')
SCL, SDA = 'B8', 'B9'
DOUT, SCK = 'A4', 'A5'
SLOTS = ('A1', 'A2', 'A3', 'B1', 'B2', 'B3')
INPUTS = (
    'A1_BOX',  # E30.A1 0x20.GPA0
    'A2_BOX',  # E30.A2 0x20.GPA1
    'A3_BOX',  # E30.A3 0x20.GPA2
    'B1_BOX',  # E30.B1 0x20.GPA3
    'B2_BOX',  # E30.B2 0x20.GPA4
    'B3_BOX',  # E30.B3 0x20.GPA5
    'A1_CLOSED',  # E31.A1 0x20.GPA6
    'A2_CLOSED',  # E31.A2 0x20.GPB0
    'A3_CLOSED',  # E31.A3 0x20.GPB1
    'B1_CLOSED',  # E31.B1 0x20.GPB2
    'B2_CLOSED',  # E31.B2 0x20.GPB3
    'B3_CLOSED',  # E31.B3 0x20.GPB4
    'A1_LOCKED',  # E32.A1 0x20.GPB5
    'A2_LOCKED',  # E32.A2 0x20.GPB6
    'A3_LOCKED',  # E32.A3 0x21.GPA0
    'B1_LOCKED',  # E32.B1 0x21.GPA1
    'B2_LOCKED',  # E32.B2 0x21.GPA2
    'B3_LOCKED',  # E32.B3 0x21.GPA3
    'TRAY_BOX',  # E35 0x21.GPA4
    'Z_TOP_SHELF',  # E36b.1 0x21.GPA5
    'Z_MIDDLE',  # E36b.2 0x21.GPA6
    'Z_BOTTOM_SHELF',  # E36b.3 0x21.GPB0
    'Z_ROOF',  # E36b.4 0x21.GPB1
    'X1_LEFT',  # E36c.1 0x21.GPB2
    'X1_CENTER',  # E36c.2 0x21.GPB3
    'X1_RIGHT',  # E36c.3 0x21.GPB4
    'X2_LEFT',  # E36c.4 0x21.GPB5
    'X2_CENTER',  # E36c.5 0x21.GPB6
    'X2_RIGHT',  # E36c.6 0x22.GPA0
    'HATCH_L_SHUT',  # E36d.1 0x22.GPA1
    'HATCH_L_OPEN',  # E36d.2 0x22.GPA2
    'HATCH_R_SHUT',  # E36d.3 0x22.GPA3
    'HATCH_R_OPEN',  # E36d.4 0x22.GPA4
    'CX_L_HOME',  # E36e.1 0x22.GPA5
    'CX_L_IN',  # E36e.2 0x22.GPA6
    'CX_R_HOME',  # E36e.3 0x22.GPB0
    'CX_R_IN',  # E36e.4 0x22.GPB1
    'CY_FRONT_HOME',  # E36e.5 0x22.GPB2
    'CY_FRONT_IN',  # E36e.6 0x22.GPB3
    'CY_REAR_HOME',  # E36e.7 0x22.GPB4
    'CY_REAR_IN',  # E36e.8 0x22.GPB5
    'SKID_RR',  # E37.4 0x22.GPB6
)
AUX_ADDR = 0x23
SEATS = (
    ('A1', 0),  # L23: GPA0 left, GPB0 right
    ('A2', 1),  # L23: GPA1 left, GPB1 right
    ('A3', 2),  # L23: GPA2 left, GPB2 right
    ('B1', 3),  # L23: GPA3 left, GPB3 right
    ('B2', 4),  # L23: GPA4 left, GPB4 right
    ('B3', 5),  # L23: GPA5 left, GPB5 right
)
AUX_INPUT = 0x40  # A6 RUN_OK, B6 BRAKE_HELD
AUX_OUTPUT = 0x80  # A7 BRAKE_REQUEST, B7 WATCHDOG
