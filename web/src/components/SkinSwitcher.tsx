// 皮肤切换入口(纯呈现层)。两种形态:
//  - wide:连接页用,四个小段钮一行排开;
//  - 默认 compact:游戏顶栏用,一粒 🎨 小胶囊,点开浮出四选项。

import { useState } from "react";
import { SKINS, SKIN_LABEL, getSkin, setSkin, type Skin } from "../skin";

export function SkinSwitcher({ wide = false }: { wide?: boolean }) {
  const [cur, setCur] = useState<Skin>(getSkin());
  const [open, setOpen] = useState(false);
  const pick = (s: Skin) => { setSkin(s); setCur(s); setOpen(false); };

  if (wide) {
    return (
      <div className="skinsw-seg" aria-label="界面皮肤">
        {SKINS.map((s) => (
          <button key={s} className={cur === s ? "skinsw-on" : ""} aria-pressed={cur === s} onClick={() => pick(s)}>
            {SKIN_LABEL[s]}
          </button>
        ))}
      </div>
    );
  }
  return (
    <span className="skinsw">
      <button className="chip chip-mini chip-btn" onClick={() => setOpen(!open)} title="切换界面皮肤">
        🎨 {SKIN_LABEL[cur]}
      </button>
      {open && (
        <span className="skinsw-menu">
          {SKINS.map((s) => (
            <button key={s} className={cur === s ? "skinsw-on" : ""} onClick={() => pick(s)}>
              {SKIN_LABEL[s]}
            </button>
          ))}
        </span>
      )}
    </span>
  );
}
