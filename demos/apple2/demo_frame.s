; unsigned frame_rest(void): wait for the next vertical blank to start.
; Returns the time it took, in units of 12 cycles. Apple IIe only.
.export _frame_rest
RDVBLBAR = $C019                ; bit 7 is clear during the blank

.code
_frame_rest:
        ldx #0
        ldy #0
@blank: iny
        bne :+
        inx
:       bit RDVBLBAR
        bpl @blank
@shown: iny
        bne :+
        inx
:       bit RDVBLBAR
        bmi @shown
        tya
        rts
