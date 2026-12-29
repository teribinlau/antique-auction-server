// 由 design/pixel-25d/build_assets.py 生成,请勿手改。
// ax/ay:面具中心与桌沿在图里的位置;px/py:叫价牌中心。
export type Pose = "idle" | "bid" | "fold" | "win";
export type Size = "far" | "near";
export interface Sprite { w: number; h: number; ax: number; ay: number; px?: number; py?: number }
export interface CharDef { dir: "L" | "R"; far: Record<Pose, Sprite>; near: Record<Pose, Sprite> }
export const SET_ORDER = ["imperial_porcelain", "imperial_jade", "lost_paintings", "silver_ingots", "silver_dollars", "copper_coins", "seals", "stamps", "curios", "paper_money"];
export const CHARS: Record<string, CharDef> = {
 "gen": {
  "dir": "R",
  "far": {
   "bid": {
    "w": 100,
    "h": 113,
    "ax": 47,
    "ay": 103,
    "px": 83,
    "py": 10
   },
   "fold": {
    "w": 89,
    "h": 113,
    "ax": 41,
    "ay": 102
   },
   "win": {
    "w": 92,
    "h": 107,
    "ax": 42,
    "ay": 102
   },
   "idle": {
    "w": 87,
    "h": 119,
    "ax": 50,
    "ay": 111
   }
  },
  "near": {
   "bid": {
    "w": 120,
    "h": 136,
    "ax": 57,
    "ay": 123,
    "px": 100,
    "py": 12
   },
   "fold": {
    "w": 107,
    "h": 136,
    "ax": 49,
    "ay": 122
   },
   "win": {
    "w": 110,
    "h": 129,
    "ax": 51,
    "ay": 123
   },
   "idle": {
    "w": 105,
    "h": 143,
    "ax": 60,
    "ay": 133
   }
  }
 },
 "fox": {
  "dir": "L",
  "far": {
   "bid": {
    "w": 86,
    "h": 103,
    "ax": 47,
    "ay": 95,
    "px": 18,
    "py": 10
   },
   "fold": {
    "w": 87,
    "h": 99,
    "ax": 47,
    "ay": 88
   },
   "win": {
    "w": 86,
    "h": 90,
    "ax": 46,
    "ay": 90
   },
   "idle": {
    "w": 69,
    "h": 96,
    "ax": 34,
    "ay": 94
   }
  },
  "near": {
   "bid": {
    "w": 103,
    "h": 124,
    "ax": 56,
    "ay": 114,
    "px": 22,
    "py": 12
   },
   "fold": {
    "w": 105,
    "h": 119,
    "ax": 57,
    "ay": 105
   },
   "win": {
    "w": 103,
    "h": 108,
    "ax": 56,
    "ay": 108
   },
   "idle": {
    "w": 83,
    "h": 116,
    "ax": 41,
    "ay": 113
   }
  }
 },
 "idol": {
  "dir": "L",
  "far": {
   "bid": {
    "w": 96,
    "h": 106,
    "ax": 59,
    "ay": 106,
    "px": 14,
    "py": 10
   },
   "fold": {
    "w": 78,
    "h": 94,
    "ax": 39,
    "ay": 94
   },
   "win": {
    "w": 117,
    "h": 96,
    "ax": 58,
    "ay": 96
   },
   "idle": {
    "w": 95,
    "h": 109,
    "ax": 47,
    "ay": 98
   }
  },
  "near": {
   "bid": {
    "w": 116,
    "h": 127,
    "ax": 71,
    "ay": 127,
    "px": 16,
    "py": 12
   },
   "fold": {
    "w": 93,
    "h": 113,
    "ax": 47,
    "ay": 113
   },
   "win": {
    "w": 141,
    "h": 116,
    "ax": 69,
    "ay": 116
   },
   "idle": {
    "w": 114,
    "h": 131,
    "ax": 57,
    "ay": 118
   }
  }
 },
 "jade": {
  "dir": "L",
  "far": {
   "bid": {
    "w": 115,
    "h": 121,
    "ax": 50,
    "ay": 121,
    "px": 21,
    "py": 10
   },
   "fold": {
    "w": 97,
    "h": 109,
    "ax": 73,
    "ay": 109
   },
   "win": {
    "w": 123,
    "h": 103,
    "ax": 64,
    "ay": 103
   },
   "idle": {
    "w": 72,
    "h": 99,
    "ax": 31,
    "ay": 94
   }
  },
  "near": {
   "bid": {
    "w": 138,
    "h": 146,
    "ax": 60,
    "ay": 146,
    "px": 25,
    "py": 12
   },
   "fold": {
    "w": 116,
    "h": 131,
    "ax": 87,
    "ay": 131
   },
   "win": {
    "w": 148,
    "h": 124,
    "ax": 77,
    "ay": 124
   },
   "idle": {
    "w": 86,
    "h": 119,
    "ax": 38,
    "ay": 113
   }
  }
 },
 "nuo": {
  "dir": "L",
  "far": {
   "idle": {
    "w": 95,
    "h": 105,
    "ax": 60,
    "ay": 97
   },
   "bid": {
    "w": 102,
    "h": 132,
    "ax": 55,
    "ay": 127,
    "px": 24,
    "py": 11
   },
   "fold": {
    "w": 84,
    "h": 98,
    "ax": 27,
    "ay": 97
   },
   "win": {
    "w": 102,
    "h": 105,
    "ax": 50,
    "ay": 105
   }
  },
  "near": {
   "idle": {
    "w": 113,
    "h": 126,
    "ax": 72,
    "ay": 116
   },
   "bid": {
    "w": 122,
    "h": 159,
    "ax": 66,
    "ay": 152,
    "px": 29,
    "py": 13
   },
   "fold": {
    "w": 101,
    "h": 117,
    "ax": 32,
    "ay": 117
   },
   "win": {
    "w": 123,
    "h": 126,
    "ax": 60,
    "ay": 125
   }
  }
 }
};
