#include <revolution/VF.h>

s32 VFipf_error_to_api_error[40] = {
    0x00000000, 0x00000016, 0x00000016, 0x00000002,
    0x00000010, 0x0000005A, 0x0000001C, 0x00000008,
    0x00000011, 0x00000008, 0x00000016, 0x0000000D,
    0x00000058, 0x00000008, 0x00000008, 0x00000008,
    0x0000000D, 0x00000005, 0x00000008, 0x0000000D,
    0x00000002, 0x00000017, 0x00000018, 0x00000015,
    0x0000000D, 0x00000001, 0x00000008, 0x00000008,
    0x00000008, 0x00000008, 0x0000000C, 0x00000016,
    0x00000016, 0x00000008, 0x00000002, 0x00000008,
    0x00000008, 0x0000001B, 0x00000009, 0x0000002E
};

s32 VFiPFAPI_convertReturnValue(s32 err) {
    return (-err | err) >> 31;
}

void* VFiPFAPI_convertReturnValue2NULL(s32 err, void* p_stream) {
    if (err) {
        return NULL;
    } else {
        return p_stream;
    }
}
s32 VFiPFAPI_convertReturnValue4unmount(s32 err) {
    if (err == 0) {
        return 0;
    }

    if (err == 1) {
        return 1;
    }

    return -1;
}
