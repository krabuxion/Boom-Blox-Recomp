#include <revolution/VF.h>

extern PDM_DISK_SET VFipdm_disk_set;

static s32 VFipdm_part_search_handle(struct PDM_PARTITION* p_part, struct PDM_PARTITION* lp_part, u16* p_handle_no) {
    u16 handle_no;

    for (handle_no = 0; handle_no < 26; handle_no++) {
        if (VFipdm_disk_set.partition_handle[handle_no].handle == lp_part && VFipdm_disk_set.partition_handle[handle_no].signature == ((u32)p_part >> 16)) {
            break;
        }
    }

    if (handle_no >= 26) {
        return 1;
    } else {
        *p_handle_no = handle_no;
        return 0;
    }
}

static s32 VFipdm_part_check_partition_handle(struct PDM_PARTITION* p_part) {
    s32 err;
    u32 part_no;
    u32 part_id;
    u32 part_sig;
    u16 handle_no;
    struct PDM_PARTITION* lp_part;

    part_no = (u32)p_part & 0xFF;
    part_id = (u32)p_part & 0xFF00;
    part_sig = (u32)p_part >> 16;

    if (((u32)p_part & 0xFF) >= 26 || part_id != 0x400 || part_sig > VFipdm_disk_set.partition[part_no].signature) {
        return 1;
    }

    lp_part = &VFipdm_disk_set.partition[part_no];
    return VFipdm_part_search_handle(p_part, lp_part, &handle_no);
}

s32 VFipdm_part_get_start_sector(struct PDM_PARTITION* p_part) {
    s32 err;
    u16 part_id;
    u16 part_index;
    struct PDM_MBR mbr_tbl;
    struct PDM_DISK_INFO disk_info;

    part_id = p_part->part_id;
    err = VFipdm_mbr_get_mbr_part_table(p_part->p_disk, &mbr_tbl);
    if (err != 0 && err != 5) {
        return err;
    }

    if (err != 5) {
        if (part_id < 4) {
            if (mbr_tbl.partition_table[part_id].lba_start_sector == 0) {
                return 7;
            }
            p_part->start_sector = mbr_tbl.partition_table[part_id].lba_start_sector;
            p_part->total_sector = mbr_tbl.partition_table[part_id].lba_num_sectors;
            p_part->partition_type = mbr_tbl.partition_table[part_id].partition_type;
            p_part->mbr_sector = mbr_tbl.current_sector;
        } else {
            part_index = 4;
            while (1) {
                err = VFipdm_mbr_get_epbr_part_table(p_part->p_disk, &mbr_tbl);
                if (err != 0 && err != 6) {
                    return err;
                }

                if (err != 6) {
                    if (part_id == part_index) {
                        p_part->start_sector = mbr_tbl.partition_table[0].lba_start_sector;
                        p_part->total_sector = mbr_tbl.partition_table[0].lba_num_sectors;
                        p_part->partition_type = mbr_tbl.partition_table[0].partition_type;
                        p_part->mbr_sector = mbr_tbl.current_sector;
                        break;
                    }
                } else {
                    return 7;
                }
                part_index++;
            }
        }
    } else {
        if (part_id >= 1) {
            return 7;
        }
        err = VFipdm_disk_get_media_information(p_part->p_disk, &disk_info);
        if (err != 0) {
            return err;
        }
        p_part->start_sector = 0;
        p_part->total_sector = disk_info.total_sectors;
        p_part->partition_type = 0;
        p_part->mbr_sector = 0;
    }
    return 0;
}
