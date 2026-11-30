#include <revolution/WUD.h>

#include <string.h>

#define DEBUGPrint WUD_DEBUGPrint

// TODO(kiwi) Is this from BTA?
#define WUD_HH_CUSTOM_EVT 15

typedef struct WUD_HH_EVT15 {
    u16 status0;   // at 0x0
    u16 status1;   // at 0x2
    u16 linkedNum; // at 0x4

    struct {
        UINT8 handle;     // at 0x0
        UINT16 queueSize; // at 0x2
        UINT16 notAckNum; // at 0x4
    } devices[];          // at 0x6
} WUD_HH_EVT15;

void bta_hh_co_data(UINT8 handle, UINT8* pReport, UINT16 len,
                    tBTA_HH_PROTO_MODE mode, UINT8 subClass, UINT8 appId) {

#pragma unused(mode)
#pragma unused(subClass)

    WUDCB* p = &_wcb;

    if (appId == 3) {
        if (p->hidRecvCB != NULL) {
            p->hidRecvCB(handle, pReport, len);
        }
    } else {
        DEBUGPrint("Invalid app_id [%d]\n", appId);
    }
}

void bta_hh_co_open(UINT8 handle, UINT8 subClass, UINT16 attrMask,
                    UINT8 appId) {

#pragma unused(handle)
#pragma unused(subClass)
#pragma unused(attrMask)
#pragma unused(appId)

    DEBUGPrint("bta_hh_co_open()\n");
}

void bta_hh_co_close(UINT8 handle, UINT8 appId) {
#pragma unused(handle)
#pragma unused(appId)

    DEBUGPrint("bta_hh_co_close()\n");
}

BOOLEAN
bta_dm_co_get_compress_memory(tBTA_SYS_ID id, UINT8** ppMemory,
                              UINT32* memorySize) {

#pragma unused(id)
#pragma unused(ppMemory)
#pragma unused(memorySize)

    return FALSE;
}
