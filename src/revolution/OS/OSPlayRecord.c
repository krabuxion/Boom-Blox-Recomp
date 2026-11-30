#include <revolution/NAND.h>
#include <revolution/OS.h>

// Why?!? :(
#define MY_SEC_TO_TICKS(x) (x * (s64)OS_SEC_TO_TICKS(1))

typedef enum {
    PLAY_RECORD_STATE_STARTED,   //!< __OSStartPlayRecord
    PLAY_RECORD_STATE_OPEN,      //!< Open play record
    PLAY_RECORD_STATE_READ,      //!< Read play record
    PLAY_RECORD_STATE_SEEK,      //!< Seek play record
    PLAY_RECORD_STATE_SET_ALARM, //!< Set alarm callback
    PLAY_RECORD_STATE_WRITE,     //!< Save play record
    PLAY_RECORD_STATE_CLOSE,     //!< Close play record
    PLAY_RECORD_STATE_CLOSED,    //!< Play record was closed
    PLAY_RECORD_STATE_TIMEOUT,   //!< Play record could not be closed
    PLAY_RECORD_STATE_STOPPED    //!< __OSStopPlayRecord
} OSPlayRecordState;

typedef struct OSPlayRecord {
    u32 checksum;          // at 0x0
    wchar_t titleName[40]; // at 0x4
    char UNK_0x54[0x4];
    s64 startTime;   // at 0x58
    s64 stopTime;    // at 0x60
    char titleId[6]; // at 0x68
    char UNK_0x6E[0x80 - 0x6E];
} OSPlayRecord;

static OSPlayRecordState PlayRecordState = PLAY_RECORD_STATE_STOPPED;

static s64 PlayRecordLastCloseTime;
static s32 PlayRecordLastError;
static BOOL PlayRecordRetry;
static BOOL PlayRecordTerminated;
static BOOL PlayRecordTerminate;
static BOOL PlayRecordError;
static BOOL PlayRecordGet;

static OSPlayRecord PlayRecord ALIGN(32);
static NANDFileInfo FileInfo;
static NANDCommandBlock Block;
static OSAlarm PlayRecordAlarm;

static void PlayRecordCallback(s32 result, NANDCommandBlock* block);

static u32 RecordCheckSum(const OSPlayRecord* playRec) {
    int i;
    const u32* ptr = (const u32*)&playRec->titleName;
    u32 checksum = 0;

    for (i = 0; i < (sizeof(OSPlayRecord) / sizeof(u32)) - 1; i++) {
        checksum += *ptr++;
    }

    return checksum;
}

DECOMP_FORCEACTIVE(OSPlayRecord_c, PlayRecord);

static void PlayRecordAlarmCallback(OSAlarm* alarm, OSContext* ctx) {
#pragma unused(alarm)
#pragma unused(ctx)

    PlayRecordCallback(NAND_RESULT_OK, NULL);
}

void __OSStartPlayRecord(void) {
    if (NANDInit() == NAND_RESULT_OK) {
        PlayRecordTerminate = FALSE;
        PlayRecordGet = FALSE;
        PlayRecordState = PLAY_RECORD_STATE_STARTED;
        PlayRecordError = FALSE;
        PlayRecordRetry = FALSE;
        PlayRecordTerminated = FALSE;
        PlayRecordLastError = NAND_RESULT_OK;
        PlayRecordCallback(NAND_RESULT_OK, NULL);
    }
}
