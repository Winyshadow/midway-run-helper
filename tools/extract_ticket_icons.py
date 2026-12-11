"""Extract Valve's Dark Carnival ticket icons from a local Dota 2 install and composite them like the game does.

Run:  pip install vpk cairosvg pillow numpy
      python tools/extract_ticket_icons.py "D:/SteamLibrary/steamapps/common/dota 2 beta/game/dota" theme/tickets

Reads pak01_dir.vpk (+ the pak01_NNN.vpk archives it points to):
  panorama/images/events/dark_carnival/tokens/token_icons/*.vsvg_c   white SVG symbols
  panorama/images/events/dark_carnival/tokens/token_mask_png.vtex_c  card shape, token_border_png.vtex_c frame
  panorama/styles/events/dark_carnival/ui_dark_carnival_token.vcss_c  per-ticket icon + gradient (.TokenName_X)
Writes one <TokenName>.png per ticket (144x192) and ticket_styles.json. The art is Valve's.
To use new tickets in the app, add them to TKIMG / TKCOL in app/index.html (base64 WebP, 108x144).
"""
import io, json, os, re, sys
import numpy as np, vpk, cairosvg
from PIL import Image

ICONS = 'panorama/images/events/dark_carnival/tokens/'
CSS = 'panorama/styles/events/dark_carnival/ui_dark_carnival_token.vcss_c'


def main(game, out):
    os.makedirs(out, exist_ok=True)
    p = vpk.open(os.path.join(game, 'pak01_dir.vpk'))
    css = ''.join(ch for ch in p.get_file(CSS).read().decode('latin-1') if 31 < ord(ch) < 127)
    icons = dict(re.findall(r'\.TokenName_(\w+) \.TokenIconImage\s*\{\s*background-image:\s*url\("s2r://' + ICONS + r'token_icons/(\w+)\.vsvg"\)', css))
    grads = {}
    for n, body in re.findall(r'\.TokenName_(\w+) \.TokenBackground\s*\{([^{}]*)\}', css):
        cols = re.findall(r'#[0-9A-Fa-f]{6}', body)
        if cols and n not in grads:
            grads[n] = [cols[0], cols[len(cols) // 2] if len(cols) > 2 else cols[0], cols[-1]]
    png = lambda f: (lambda d: Image.open(io.BytesIO(d[d.find(b'\x89PNG'):d.find(b'IEND') + 8])))(p.get_file(ICONS + f).read())
    mask = np.asarray(png('token_mask_png.vtex_c').convert('L')).astype(np.float32)
    border = png('token_border_png.vtex_c').convert('RGBA')
    W, H = border.size
    rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    done = []
    for n, icon in icons.items():
        if n not in grads:
            continue
        f, m, t = map(rgb, grads[n])
        y = np.linspace(0, 1, H)[:, None, None]
        g = np.where(y < .5, f + (m - f) * (y / .5), m + (t - m) * ((y - .5) / .5)) * np.ones((1, W, 1))
        im = Image.fromarray(np.dstack([g, mask]).astype(np.uint8), 'RGBA')
        try:
            svg = p.get_file(ICONS + 'token_icons/' + icon + '.vsvg_c').read()
        except OSError as e:
            print('skipped', n, '(archive not found:', e.filename, ')'); continue
        svg = svg[svg.find(b'<svg'):svg.rfind(b'</svg>') + 6]
        sz = int(W * .62)
        im.alpha_composite(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg, output_width=sz, output_height=sz))).convert('RGBA'), ((W - sz) // 2, (H - sz) // 2))
        im.alpha_composite(border)
        im.save(os.path.join(out, n + '.png')); done.append(n)
    json.dump({'icons': icons, 'grads': grads}, open(os.path.join(out, 'ticket_styles.json'), 'w'), indent=1)
    print(len(done), 'tickets ->', out)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'theme/tickets')
