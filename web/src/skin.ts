// 皮肤系统(纯呈现层):URL ?skin=pixel|paint|catalogue 选肤,localStorage 记住,
// 应用方式只是给 <html> 挂 data-skin 属性,所有视觉差异都在 skins/*.css 里。
// 不带参数且从未选择过 → 无 data-skin = 官方默认外观,对现有玩家零影响。

export type Skin = "default" | "pixel" | "paint" | "catalogue";

export const SKIN_LABEL: Record<Skin, string> = {
  default: "原版",
  pixel: "像素",
  paint: "手绘",
  catalogue: "图录",
};
export const SKINS: Skin[] = ["default", "pixel", "paint", "catalogue"];

const LS_KEY = "aa.skin";
const VALID = new Set(SKINS);

function apply(s: Skin) {
  if (s === "default") delete document.documentElement.dataset.skin;
  else document.documentElement.dataset.skin = s;
}

const listeners = new Set<() => void>();
/** 供 useSyncExternalStore 订阅皮肤变化 */
export function subscribeSkin(fn: () => void): () => void {
  listeners.add(fn);
  return () => { listeners.delete(fn); };
}

export function getSkin(): Skin {
  const s = document.documentElement.dataset.skin as Skin | undefined;
  return s && VALID.has(s) ? s : "default";
}

export function setSkin(s: Skin) {
  if (!VALID.has(s)) s = "default";
  try { localStorage.setItem(LS_KEY, s); } catch { /* 隐私模式等 */ }
  apply(s);
  for (const fn of listeners) fn();
}

/** 启动时调用:URL 参数优先(并记住),否则用上次选择,否则默认原版 */
export function initSkin() {
  let s: Skin | null = null;
  const q = new URLSearchParams(location.search).get("skin");
  if (q !== null) {
    s = (VALID.has(q as Skin) ? q : "default") as Skin; // ?skin=乱写 → 回原版
    try { localStorage.setItem(LS_KEY, s); } catch { /* ignore */ }
  } else {
    const saved = localStorage.getItem(LS_KEY);
    if (saved && VALID.has(saved as Skin)) s = saved as Skin;
  }
  if (s && s !== "default") apply(s);
}
