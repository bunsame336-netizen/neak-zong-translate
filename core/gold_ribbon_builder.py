import os, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

BASE_DIR = Path(__file__).resolve().parent.parent
FONTS_DIR = BASE_DIR / "fonts"

def create_3d_gold_curved_ribbon(
    width: int = 720,
    height: int = 110,
    top_text: str = "✨ ទទួលផ្សាយពាណិជ្ជកម្ម / Sponsor ✨",
    bot_text: str = "📞 088 9 111 400 | Telegram: @KH_Admin168",
    output_path: str = "scratch/test_ribbon.png"
) -> str:
    """
    Renders an authentic, luxury 3D Metallic Curved Gold Ribbon Banner with:
    - 3D Swallowtail notched side wings with shadows and back folds
    - Curved pill arc center body with 5-stop metallic gold gradient
    - Specular gloss light reflection
    - 👑 VIP Crest on left, ⚡ Speed Crest on right
    - Embossed high-contrast Khmer typography
    """
    total_w = max(300, int(width))
    total_h = max(44, int(height))
    img = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    
    # Dimensions of main ribbon body (sleek, cute & compact)
    wing_w = int(total_w * 0.065)
    wing_h = int(total_h * 0.62)
    body_margin_x = wing_w - 4
    body_w = total_w - (body_margin_x * 2)
    body_h = int(total_h * 0.78)
    body_y = int((total_h - body_h) / 2) - 2
    
    # 1. Left Wing (Swallowtail notched tail)
    lw_x = 4
    lw_y = body_y + 8
    left_wing_pts = [
        (body_margin_x + 8, lw_y),
        (body_margin_x + 8, lw_y + wing_h),
        (lw_x, lw_y + wing_h),
        (lw_x + int(wing_w * 0.45), lw_y + int(wing_h * 0.5)),
        (lw_x, lw_y)
    ]
    
    # 2. Right Wing (Swallowtail notched tail)
    rw_x = total_w - 4
    rw_y = body_y + 8
    right_wing_pts = [
        (total_w - body_margin_x - 8, rw_y),
        (total_w - body_margin_x - 8, rw_y + wing_h),
        (rw_x, rw_y + wing_h),
        (rw_x - int(wing_w * 0.45), rw_y + int(wing_h * 0.5)),
        (rw_x, rw_y)
    ]
    
    # Drop shadows layer
    shadow_img = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow_img)
    s_draw.polygon(left_wing_pts, fill=(0, 0, 0, 140))
    s_draw.polygon(right_wing_pts, fill=(0, 0, 0, 140))
    s_draw.rounded_rectangle([body_margin_x, body_y + 4, body_margin_x + body_w, body_y + body_h + 6], radius=int(body_h/2), fill=(0, 0, 0, 180))
    shadow_img = shadow_img.filter(ImageFilter.GaussianBlur(5))
    img.alpha_composite(shadow_img)
    
    draw = ImageDraw.Draw(img)
    
    # Draw Left Wing Gradient (Darker burnished gold)
    wing_img_l = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    w_draw_l = ImageDraw.Draw(wing_img_l)
    for y in range(lw_y, lw_y + wing_h + 1):
        ratio = (y - lw_y) / max(1, wing_h)
        r = int(140 + ratio * 40 - ratio * ratio * 70)
        g = int(100 + ratio * 35 - ratio * ratio * 60)
        b = int(20 + ratio * 15 - ratio * ratio * 20)
        w_draw_l.line([(0, y), (total_w, y)], fill=(r, g, b, 255))
    
    mask_l = Image.new("L", (total_w, total_h), 0)
    ImageDraw.Draw(mask_l).polygon(left_wing_pts, fill=255)
    img.paste(wing_img_l, (0, 0), mask_l)
    draw.polygon(left_wing_pts, outline=(255, 220, 120, 220), width=1)
    
    # Left 3D Fold
    fold_l_pts = [
        (body_margin_x, lw_y + wing_h - 6),
        (body_margin_x + 12, lw_y + wing_h - 6),
        (body_margin_x, lw_y + wing_h + 6)
    ]
    draw.polygon(fold_l_pts, fill=(45, 25, 2, 255))

    # Draw Right Wing Gradient
    wing_img_r = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    w_draw_r = ImageDraw.Draw(wing_img_r)
    for y in range(rw_y, rw_y + wing_h + 1):
        ratio = (y - rw_y) / max(1, wing_h)
        r = int(140 + ratio * 40 - ratio * ratio * 70)
        g = int(100 + ratio * 35 - ratio * ratio * 60)
        b = int(20 + ratio * 15 - ratio * ratio * 20)
        w_draw_r.line([(0, y), (total_w, y)], fill=(r, g, b, 255))
    
    mask_r = Image.new("L", (total_w, total_h), 0)
    ImageDraw.Draw(mask_r).polygon(right_wing_pts, fill=255)
    img.paste(wing_img_r, (0, 0), mask_r)
    draw.polygon(right_wing_pts, outline=(255, 220, 120, 220), width=1)
    
    # Right 3D Fold
    fold_r_pts = [
        (total_w - body_margin_x, rw_y + wing_h - 6),
        (total_w - body_margin_x - 12, lw_y + wing_h - 6),
        (total_w - body_margin_x, rw_y + wing_h + 6)
    ]
    draw.polygon(fold_r_pts, fill=(45, 25, 2, 255))
    
    # 3. Main Center Ribbon Body with Multi-stop Metallic Gold Gradient
    body_box = [body_margin_x, body_y, body_margin_x + body_w, body_y + body_h]
    body_img = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(body_img)
    
    for y in range(body_y, body_y + body_h + 1):
        ratio = (y - body_y) / max(1, body_h)
        if ratio < 0.22:
            r = int(255)
            g = int(253 - (ratio / 0.22) * 38)
            b = int(230 - (ratio / 0.22) * 230)
        elif ratio < 0.52:
            r = int(255 - ((ratio - 0.22) / 0.30) * 26)
            g = int(215 - ((ratio - 0.22) / 0.30) * 48)
            b = int(0 + ((ratio - 0.22) / 0.30) * 20)
        elif ratio < 0.80:
            r = int(229 - ((ratio - 0.52) / 0.28) * 50)
            g = int(167 - ((ratio - 0.52) / 0.28) * 42)
            b = int(20 - ((ratio - 0.52) / 0.28) * 8)
        else:
            r = int(179 - ((ratio - 0.80) / 0.20) * 69)
            g = int(125 - ((ratio - 0.80) / 0.20) * 51)
            b = int(12 - ((ratio - 0.80) / 0.20) * 10)
        b_draw.line([(body_margin_x - 10, y), (body_margin_x + body_w + 10, y)], fill=(r, g, b, 255))
    
    # Specular shine bar at 45 degree angle
    shine_img = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(shine_img)
    sh_x = body_margin_x + int(body_w * 0.42)
    sh_draw.polygon([
        (sh_x - 30, body_y - 10),
        (sh_x + 15, body_y - 10),
        (sh_x + 55, body_y + body_h + 10),
        (sh_x + 10, body_y + body_h + 10)
    ], fill=(255, 255, 255, 85))
    shine_img = shine_img.filter(ImageFilter.GaussianBlur(8))
    body_img.alpha_composite(shine_img)
    
    # Mask body with curved rounded rectangle
    mask_body = Image.new("L", (total_w, total_h), 0)
    corner_r = int(body_h / 2.2)
    ImageDraw.Draw(mask_body).rounded_rectangle(body_box, radius=corner_r, fill=255)
    img.paste(body_img, (0, 0), mask_body)
    
    # Inset & Outline
    draw.rounded_rectangle(body_box, radius=corner_r, outline=(255, 248, 190, 240), width=2)
    inner_box = [body_box[0] + 1, body_box[1] + 1, body_box[2] - 1, body_box[3] - 1]
    draw.rounded_rectangle(inner_box, radius=corner_r - 1, outline=(255, 255, 255, 120), width=1)
    
    # 4. Badges (Medals) Left & Right
    badge_r = int(body_h * 0.28)
    badge_y = body_y + int(body_h / 2)
    badge_lx = body_margin_x + badge_r + 10
    badge_rx = body_margin_x + body_w - badge_r - 10
    
    draw.circle((badge_lx, badge_y), badge_r + 2, fill=(80, 50, 4, 255), outline=(255, 230, 140, 255), width=2)
    draw.circle((badge_lx, badge_y), badge_r - 2, fill=(40, 22, 2, 255))
    draw.circle((badge_rx, badge_y), badge_r + 2, fill=(80, 50, 4, 255), outline=(255, 230, 140, 255), width=2)
    draw.circle((badge_rx, badge_y), badge_r - 2, fill=(40, 22, 2, 255))
    
    # 5. Fonts & Text
    font_bold = str(FONTS_DIR / "KhmerOSsiemreap.ttf")
    if not os.path.exists(font_bold):
        font_bold = str(FONTS_DIR / "Siemreap.ttf")
    
    import re as _re
    def _clean_ttf_text(s: str) -> str:
        s = _re.sub(r'[\U00010000-\U0010FFFF\u2600-\u27BF\uFE0F]', '', str(s or ''))
        return _re.sub(r'\s+', ' ', s).strip()

    top_text = _clean_ttf_text(top_text)
    bot_text = _clean_ttf_text(bot_text)

    avail_text_w = (badge_rx - badge_r - 15) - (badge_lx + badge_r + 15)
    
    # Auto-fit top font
    top_size = max(11, int(body_h * 0.34))
    f_top = None
    while top_size >= 10:
        try:
            f = ImageFont.truetype(font_bold, top_size)
            bbox = draw.textbbox((0, 0), top_text, font=f)
            if (bbox[2] - bbox[0]) <= avail_text_w:
                f_top = f
                break
        except Exception:
            break
        top_size -= 1
    if not f_top:
        f_top = ImageFont.truetype(font_bold, 10) if os.path.exists(font_bold) else ImageFont.load_default()
        
    # Auto-fit bottom font
    bot_size = max(10, int(body_h * 0.28))
    f_bot = None
    while bot_size >= 9:
        try:
            f = ImageFont.truetype(font_bold, bot_size)
            bbox = draw.textbbox((0, 0), bot_text, font=f)
            if (bbox[2] - bbox[0]) <= avail_text_w:
                f_bot = f
                break
        except Exception:
            break
        bot_size -= 1
    if not f_bot:
        f_bot = ImageFont.truetype(font_bold, 9) if os.path.exists(font_bold) else ImageFont.load_default()
        
    try:
        f_icon = ImageFont.truetype("seguiemj.ttf", max(10, int(badge_r * 0.95)))
        draw.text((badge_lx, badge_y), "👑", font=f_icon, fill=(255, 235, 100, 255), anchor="mm")
        draw.text((badge_rx, badge_y), "⚡", font=f_icon, fill=(255, 220, 50, 255), anchor="mm")
    except Exception:
        draw.text((badge_lx, badge_y), "VIP", font=f_bot, fill=(255, 235, 100, 255), anchor="mm")
        draw.text((badge_rx, badge_y), "AI", font=f_bot, fill=(255, 220, 50, 255), anchor="mm")

    center_x = int(total_w / 2)
    text_y_top = body_y + int(body_h * 0.30)
    text_y_bot = body_y + int(body_h * 0.72)
    
    def draw_embossed_text(x, y, text, font, fill_color, stroke_color, stroke_w=1):
        draw.text((x + 1, y + 1), text, font=font, fill=(0, 0, 0, 200), anchor="mm")
        draw.text((x, y), text, font=font, fill=fill_color, stroke_width=stroke_w, stroke_fill=stroke_color, anchor="mm")

    sw = 1 if total_h <= 65 else 2
    draw_embossed_text(center_x, text_y_top, top_text, f_top, (255, 255, 255, 255), (60, 35, 2, 255), stroke_w=sw)
    draw_embossed_text(center_x, text_y_bot, bot_text, f_bot, (255, 245, 170, 255), (45, 25, 2, 255), stroke_w=sw)
    
    out_p = Path(output_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(out_p), "PNG")
    return str(out_p)
