#include <revolution/VF.h>

s32 VFiPFFAT16_WriteFATEntry(struct PF_VOLUME* p_vol, u32 cluster, u32 value) {
    s32 err;
    u32 fat_offset;
    u16 fat_sector;
    u16 offset_in_sector;
    u8 buf[2];

    if (!p_vol) {
        return 10;
    }

    if (!((cluster >= 2) && (cluster < p_vol->bpb.num_clusters + 2)) && (cluster != 0) && (cluster != 1)) {
        return 14;
    }

    fat_offset = cluster << 1;
    fat_sector = (u16)(p_vol->bpb.active_FAT_sector + (fat_offset >> p_vol->bpb.log2_bytes_per_sector));
    offset_in_sector = fat_offset & (p_vol->bpb.bytes_per_sector - 1);

    *(u16*)buf = SWAP16(value);

    err = VFiPFSEC_WriteFAT(p_vol, buf, fat_sector, offset_in_sector, 2);

    return err;
}
