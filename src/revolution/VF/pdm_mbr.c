#include <revolution/VF.h>

extern PDM_DISK_SET VFipdm_disk_set;

s32 VFipdm_mbr_get_table(u8* buf, u32 sector, struct PDM_MBR* p_mbr_tbl) {
    u8* p_buf;
    u16 cs_val;
    u32 i;

    if (!buf || !p_mbr_tbl) {
        return 1;
    }
    if (!sector) {
        p_mbr_tbl->epbr_base_sector = 0;
        p_mbr_tbl->current_sector = 0;
    } else {
        if (!p_mbr_tbl->epbr_base_sector) {
            p_mbr_tbl->epbr_base_sector = sector;
        }
        p_mbr_tbl->current_sector = sector;
    }

    p_buf = buf + 446;
    for (i = 0; i < 4; ++i) {
        p_mbr_tbl->partition_table[i].boot_flag = p_buf[0];
        p_mbr_tbl->partition_table[i].partition_type = p_buf[4];
        p_mbr_tbl->partition_table[i].s_head = p_buf[1];

        cs_val = p_buf[2] | (p_buf[3] << 8);
        p_mbr_tbl->partition_table[i].s_cylinder = ((cs_val << 2) & 0x300) + (cs_val >> 8);
        p_mbr_tbl->partition_table[i].s_sector = cs_val & 0x3F;

        p_mbr_tbl->partition_table[i].e_head = ((p_buf[6] << 8) & 0xFF00) | (p_buf[5] & 0xFFFF00FF);

        cs_val = p_buf[6] | (p_buf[7] << 8);
        p_mbr_tbl->partition_table[i].e_cylinder = ((cs_val << 2) & 0x300) + (cs_val >> 8);
        p_mbr_tbl->partition_table[i].e_sector = cs_val & 0x3F;

        p_mbr_tbl->partition_table[i].lba_start_sector = p_buf[8] | (p_buf[9] << 8) | (p_buf[10] << 16) | (p_buf[11] << 24);
        p_mbr_tbl->partition_table[i].lba_num_sectors = p_buf[12] | (p_buf[13] << 8) | (p_buf[14] << 16) | (p_buf[15] << 24);

        p_buf += 16;
    }

    return 0;
}
