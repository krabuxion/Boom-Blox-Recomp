#include <revolution/GX.h>

#include <math.h>

#define XF_MEM_LOBJ_SIZE 16

void GXInitLightAttnA(GXLightObj* light, f32 a, f32 b, f32 c) {
    GXLightObjImpl* impl = (GXLightObjImpl*)light;

    impl->aa = a;
    impl->ab = b;
    impl->ac = c;
}

void GXInitLightAttnK(GXLightObj* light, f32 a, f32 b, f32 c) {
    GXLightObjImpl* impl = (GXLightObjImpl*)light;

    impl->ka = a;
    impl->kb = b;
    impl->kc = c;
}

void GXInitLightPos(GXLightObj* light, f32 x, f32 y, f32 z) {
    GXLightObjImpl* impl = (GXLightObjImpl*)light;

    impl->posX = x;
    impl->posY = y;
    impl->posZ = z;
}

void GXInitLightColor(GXLightObj* light, GXColor color) {
    GXLightObjImpl* impl = (GXLightObjImpl*)light;
    *(u32*)&impl->color = *(u32*)&color;
}

// TODO(kiwi) This inline is fake, and also is a fake match (r6 hardcoded)
inline void WriteLightObj(register volatile void* dst,
                          register const GXLightObjImpl* src) {
    register u32 color;
    register f32 ps_0, ps_1, ps_2, ps_3, ps_4, ps_5;

    ASM_VOLATILE(
        lwz color, src->color
        xor r6, r6, r6 // make zero
        psq_l ps_0, GXLightObjImpl.aa(src),   0, 0
        psq_l ps_1, GXLightObjImpl.ac(src),   0, 0
        psq_l ps_2, GXLightObjImpl.kb(src),   0, 0
        psq_l ps_3, GXLightObjImpl.posX(src), 0, 0
        psq_l ps_4, GXLightObjImpl.posZ(src), 0, 0
        psq_l ps_5, GXLightObjImpl.dirY(src), 0, 0

        stw r6, 0(dst)
        stw r6, 0(dst)
        stw r6, 0(dst)
            
        stw color,   0(dst)
        psq_st ps_0, 0(dst), 0, 0
        psq_st ps_1, 0(dst), 0, 0
        psq_st ps_2, 0(dst), 0, 0
        psq_st ps_3, 0(dst), 0, 0
        psq_st ps_4, 0(dst), 0, 0
        psq_st ps_5, 0(dst), 0, 0
    )
}

void GXLoadLightObjIndx(u16 index, GXLightID id) {
    u32 num;

    num = 31 - __cntlzw(id);
    num = (num % 8) * XF_MEM_LOBJ_SIZE;

    GX_FIFO_LOAD_INDX_D(num + GX_XF_MEM_LIGHTOBJ, XF_MEM_LOBJ_SIZE - 1, index);
    gxdt->lastWriteWasXF = TRUE;
}

void GXSetChanAmbColor(GXChannelID chan, GXColor color) {
    u32 ambColor;
    u32 colorId;

    switch (chan) {
    case GX_COLOR0:
        ambColor =
            GX_BITSET_TRUNC(*(u32*)&gxdt->ambColors[0], 0, 24, *(u32*)&color);
        colorId = 0;
        break;
    case GX_COLOR1:
        ambColor =
            GX_BITSET_TRUNC(*(u32*)&gxdt->ambColors[1], 0, 24, *(u32*)&color);
        colorId = 1;
        break;
    case GX_ALPHA0:
        ambColor = GX_BITSET_TRUNC(*(u32*)&gxdt->ambColors[0], 24, 8, color.a);
        colorId = 0;
        break;
    case GX_ALPHA1:
        ambColor = GX_BITSET_TRUNC(*(u32*)&gxdt->ambColors[1], 24, 8, color.a);
        colorId = 1;
        break;
    case GX_COLOR0A0:
        ambColor = *(u32*)&color;
        colorId = 0;
        break;
    case GX_COLOR1A1:
        ambColor = *(u32*)&color;
        colorId = 1;
        break;
    default:
        return;
    }

    gxdt->gxDirtyFlags |= GX_DIRTY_AMB_COLOR0 << colorId;
    *(u32*)&gxdt->ambColors[colorId] = ambColor;
}

void GXSetChanMatColor(GXChannelID chan, GXColor color) {
    u32 matColor;
    u32 colorId;

    switch (chan) {
    case GX_COLOR0:
        matColor =
            GX_BITSET_TRUNC(*(u32*)&gxdt->matColors[0], 0, 24, *(u32*)&color);
        colorId = 0;
        break;
    case GX_COLOR1:
        matColor =
            GX_BITSET_TRUNC(*(u32*)&gxdt->matColors[1], 0, 24, *(u32*)&color);
        colorId = 1;
        break;
    case GX_ALPHA0:
        matColor = GX_BITSET_TRUNC(*(u32*)&gxdt->matColors[0], 24, 8, color.a);
        colorId = 0;
        break;
    case GX_ALPHA1:
        matColor = GX_BITSET_TRUNC(*(u32*)&gxdt->matColors[1], 24, 8, color.a);
        colorId = 1;
        break;
    case GX_COLOR0A0:
        matColor = *(u32*)&color;
        colorId = 0;
        break;
    case GX_COLOR1A1:
        matColor = *(u32*)&color;
        colorId = 1;
        break;
    default:
        return;
    }

    gxdt->gxDirtyFlags |= GX_DIRTY_MAT_COLOR0 << colorId;
    *(u32*)&gxdt->matColors[colorId] = matColor;
}

void GXSetNumChans(u8 num) {
    GX_BP_SET_GENMODE_NUMCOLORS(gxdt->genMode, num);
    gxdt->gxDirtyFlags |= GX_DIRTY_NUM_COLORS;
    gxdt->gxDirtyFlags |= GX_DIRTY_GEN_MODE;
}

void GXSetChanCtrl(GXChannelID chan, GXBool enable, GXColorSrc ambSrc,
                   GXColorSrc matSrc, GXLightID lightMask, GXDiffuseFn diffFn,
                   GXAttnFn attnFn) {
    u32 regIdx = (u32)chan % 4;
    u32 reg = 0;

    GX_XF_SET_COLOR0CNTRL_LIGHT(reg, enable);
    GX_XF_SET_COLOR0CNTRL_MATSRC(reg, matSrc);
    GX_XF_SET_COLOR0CNTRL_AMBSRC(reg, ambSrc);
    GX_XF_SET_COLOR0CNTRL_DIFFUSEATTN(reg, attnFn == GX_AF_SPEC ? GX_DF_NONE
                                                                : diffFn);
    GX_XF_SET_COLOR0CNTRL_ATTNENABLE(reg, attnFn != GX_AF_NONE);
    GX_XF_SET_COLOR0CNTRL_ATTNSELECT(reg, attnFn != GX_AF_SPEC);
    GX_XF_SET_COLOR0CNTRL_LMASKLO(reg, (u32)lightMask);
    GX_XF_SET_COLOR0CNTRL_LMASKHI(reg, (u32)lightMask >> 4);

    gxdt->colorControl[regIdx] = reg;
    gxdt->gxDirtyFlags |= GX_DIRTY_CHAN_COLOR0 << (regIdx);

    if (chan == GX_COLOR0A0) {
        gxdt->colorControl[GX_ALPHA0] = reg;
        gxdt->gxDirtyFlags |= GX_DIRTY_CHAN_COLOR0;
        gxdt->gxDirtyFlags |= GX_DIRTY_CHAN_ALPHA0;
    } else if (chan == GX_COLOR1A1) {
        gxdt->colorControl[GX_ALPHA1] = reg;
        gxdt->gxDirtyFlags |= GX_DIRTY_CHAN_COLOR1;
        gxdt->gxDirtyFlags |= GX_DIRTY_CHAN_ALPHA1;
    }
}
