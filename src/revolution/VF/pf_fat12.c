#include <revolution/VF.h>

s32 VFiPFFAT12_WriteFATEntry(struct PF_VOLUME* p_vol, u16 cluster, u16 value) {
    s32 err;
    u16 fat_offset;
    u16 fat_sector;
    u16 offset_in_sector;
    u16 fat_sector2;
    u16 offset_in_sector2;
    u16 word;
    u8 buf[2];

    if (!p_vol) {
        return 10;
    }
    if (!((cluster >= 2) && (cluster < p_vol->bpb.num_clusters + 2)) && (cluster != 0) && (cluster != 1)) {
        return 14;
    }

    fat_offset = (u16)(cluster + (cluster >> 1));
    fat_sector = (u16)(p_vol->bpb.active_FAT_sector + (fat_offset >> p_vol->bpb.log2_bytes_per_sector));
    offset_in_sector = (u16)(fat_offset & (p_vol->bpb.bytes_per_sector - 1));

    if ((cluster & 1) != 0) {
        err = VFiPFSEC_ReadFAT(p_vol, buf, fat_sector, offset_in_sector, 1);
        if (err != 0) {
            return err;
        }
        word = (u16)((value << 4) + (buf[0] & 0xF));
    } else {
        fat_sector2 = (u16)(p_vol->bpb.active_FAT_sector + ((fat_offset + 1) >> p_vol->bpb.log2_bytes_per_sector));
        offset_in_sector2 = (u16)((fat_offset + 1) & (p_vol->bpb.bytes_per_sector - 1));

        err = VFiPFSEC_ReadFAT(p_vol, buf, fat_sector2, offset_in_sector2, 1);
        if (err != 0) {
            return err;
        }
        word = (u16)(((buf[0] << 8) & 0xF000) + (value & 0xFFF));
    }

    *(u16*)buf = SWAP16(word);

    if (offset_in_sector < p_vol->bpb.bytes_per_sector - 1) {
        err = VFiPFSEC_WriteFAT(p_vol, buf, fat_sector, offset_in_sector, 2);
    } else {
        err = VFiPFSEC_WriteFAT(p_vol, buf, fat_sector, offset_in_sector, 1);
        if (err == 0) {
            err = VFiPFSEC_WriteFAT(p_vol, &buf[1], fat_sector + 1, 0, 1);
        }
    }

    return err;
}
