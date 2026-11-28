// Float conversion helper (game code). Compiled with the Wii-family compiler:
// float->int scheduling (stwu before fctiwz) matches the original binary.
// Real name unknown, so the auto-generated symbol name is kept.
extern "C" int fn_80040958(float f) {
    return (int)f;
}
