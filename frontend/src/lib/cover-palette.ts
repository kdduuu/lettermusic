/** One predominant color, not a gradient or a collection of accent colors. */
export function dominantCoverColor(pixels: Uint8ClampedArray): [number, number, number] | null {
  const bins = new Map<string, { count: number; r: number; g: number; b: number }>();
  for (let i = 0; i + 3 < pixels.length; i += 4) {
    if (pixels[i + 3] < 224) continue;
    const r = pixels[i], g = pixels[i + 1], b = pixels[i + 2];
    const max = Math.max(r, g, b), min = Math.min(r, g, b);
    const delta = max - min;
    let key: string;
    if (min >= 230) key = "white";
    else if (max <= 38) key = "black";
    else if (delta < 25) key = "gray:" + Math.floor((max + min) / 64);
    else {
      let hue = max === r ? (g - b) / delta : max === g ? 2 + (b - r) / delta : 4 + (r - g) / delta;
      hue = (hue * 60 + 360) % 360;
      key = "color:" + (Math.round(hue / 30) % 12) + ":" + Math.floor((max + min) / 128);
    }
    const bin = bins.get(key) ?? { count: 0, r: 0, g: 0, b: 0 };
    bin.count++; bin.r += r; bin.g += g; bin.b += b;
    bins.set(key, bin);
  }
  let winner: string | undefined;
  let count = 0;
  for (const [key, bin] of bins) {
    if (bin.count > count) { winner = key; count = bin.count; }
  }
  if (!winner) return null;
  if (winner === "white") return [255, 255, 255];
  if (winner === "black") return [12, 12, 12];
  const bin = bins.get(winner)!;
  return [bin.r, bin.g, bin.b].map(channel => Math.round(channel / count)) as [number, number, number];
}

export function paletteFromImage(image: HTMLImageElement): [number, number, number] | null {
  // The optimized Next image is same-origin; external fallback images may be unreadable.
  try {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 48;
    const context = canvas.getContext("2d", { willReadFrequently: true });
    if (!context || !image.naturalWidth) return null;
    context.drawImage(image, 0, 0, 48, 48);
    return dominantCoverColor(context.getImageData(0, 0, 48, 48).data);
  } catch {
    return null;
  }
}

export function prefersDarkInk(rgb: [number, number, number]) {
  const [r, g, b] = rgb.map(value => {
    const normalized = value / 255;
    return normalized <= 0.04045 ? normalized / 12.92 : ((normalized + 0.055) / 1.055) ** 2.4;
  });
  return .2126 * r + .7152 * g + .0722 * b > .179;
}
