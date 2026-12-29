// 像素皮肤的对局画面:一整个拍卖厅场景。
//  - 场景按「逻辑像素」排版(宽 640),整体等比放大;竖持手机时旋转 90°。
//  - 对手按出价顺序从右往左落座,面具由 playerId 决定,所有人看到的都一致。
//  - 只做呈现与发送动作,规则判断全在服务端。

import { useEffect, useMemo, useState, type CSSProperties, type ReactNode } from "react";
import { client, type BannerMsg, type Snapshot } from "../../client";
import { DENOMS, moneyCount, moneyTotal, type Card, type Denom, type GameStateView, type Money, type Opponent } from "../../protocol";
import { setSkin, SKINS, SKIN_LABEL } from "../../skin";
import { CHARS, SET_ORDER, type Pose, type Size } from "./sprites";
import "./pixel-game.css";

const ROOM_W = 640, ROOM_H = 360, MIN_H = 288;
const MASKS = ["gen", "fox", "idol", "jade", "nuo"];
const asset = (name: string) => `/pixel/${name}.webp`;

interface SetInfo { glyph: string; name: string; color: string }
const SETS: Record<string, SetInfo> = {
  lost_paintings: { glyph: "画", name: "古画", color: "#856e54" },
  imperial_jade: { glyph: "玉", name: "玉器", color: "#2c8a6c" },
  imperial_porcelain: { glyph: "瓷", name: "瓷器", color: "#3a64b0" },
  silver_ingots: { glyph: "银", name: "银锭", color: "#707e8e" },
  silver_dollars: { glyph: "洋", name: "龙洋", color: "#5a7096" },
  copper_coins: { glyph: "钱", name: "铜钱", color: "#a46830" },
  seals: { glyph: "印", name: "印玺", color: "#b23832" },
  stamps: { glyph: "邮", name: "邮票", color: "#3e8668" },
  curios: { glyph: "珍", name: "奇珍", color: "#967652" },
  paper_money: { glyph: "钞", name: "旧钞", color: "#928448" },
};
const setOf = (id: string): SetInfo => SETS[id] ?? { glyph: "?", name: "未知", color: "#666" };

const BILL_COLOR: Record<Denom, string> = {
  "0": "#706c70", "10": "#36804c", "50": "#2e68aa", "100": "#7c4eb0", "200": "#b84c3c", "500": "#a87414",
};
const BILL_PIC: Record<Denom, number> = { "0": -1, "10": 0, "50": 1, "100": 2, "200": 3, "500": 4 };

// ── 座位(房间坐标):中心 x、桌沿 y、远近、朝向、名牌位置 ─────────
interface Seat { cx: number; by: number; size: Size; face: "L" | "R"; px: number; py: number; pw: number }
const S = {
  left: { cx: 146, by: 243, size: "near", face: "R", px: 50, py: 64, pw: 110 },
  backLeft: { cx: 252, by: 192, size: "far", face: "R", px: 164, py: 41, pw: 104 },
  center: { cx: 318, by: 192, size: "far", face: "L", px: 372, py: 72, pw: 104 },
  backRight: { cx: 386, by: 192, size: "far", face: "L", px: 348, py: 41, pw: 104 },
  right: { cx: 508, by: 243, size: "near", face: "L", px: 482, py: 64, pw: 110 },
} satisfies Record<string, Seat>;
/** 按人数取座位;第一个是我的下家,坐右手边 */
const SEATING: Record<number, Seat[]> = {
  1: [S.center],
  2: [S.right, S.left],
  3: [S.right, S.center, S.left],
  4: [S.right, S.backRight, S.backLeft, S.left],
};

function useStage() {
  const [stage, setStage] = useState(measure);
  useEffect(() => {
    const on = () => setStage(measure());
    window.addEventListener("resize", on);
    window.addEventListener("orientationchange", on);
    return () => { window.removeEventListener("resize", on); window.removeEventListener("orientationchange", on); };
  }, []);
  return stage;
}
function measure() {
  const probe = document.createElement("div");
  probe.style.cssText = "position:fixed;visibility:hidden;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)";
  document.body.appendChild(probe);
  const cs = getComputedStyle(probe);
  const inset = { t: parseFloat(cs.paddingTop) || 0, r: parseFloat(cs.paddingRight) || 0, b: parseFloat(cs.paddingBottom) || 0, l: parseFloat(cs.paddingLeft) || 0 };
  probe.remove();
  const vw = window.innerWidth, vh = window.innerHeight, portrait = vh > vw;
  const long = Math.max(vw, vh), short = Math.min(vw, vh);
  const k = Math.min(long / ROOM_W, short / MIN_H);
  return {
    portrait, k, W: long / k, H: short / k,
    left: (portrait ? inset.t : inset.l) / k,
    right: (portrait ? inset.b : inset.r) / k,
  };
}

const nameOf = (state: GameStateView, id: number) =>
  id === state.me.playerId ? "你" : state.opponents.find((o) => o.playerId === id)?.playerName ?? `玩家${id + 1}`;

export function PixelGameView({ snap }: { snap: Snapshot }) {
  const state = snap.state!;
  const me = state.me.playerId;
  const stage = useStage();
  const [picked, setPicked] = useState<Money>({});
  const [panel, setPanel] = useState<null | "log" | "skin" | "targets">(null);
  const [detail, setDetail] = useState<{ title: string; cards: Card[] } | null>(null);
  const winner = useFlash(snap);

  const iAmInitiator = me === state.dealInitiator, iAmTarget = me === state.dealTarget;
  const offered = snap.dealSubmittedByMe || (iAmInitiator ? !!state.dealInitiatorSubmitted : iAmTarget && !!state.dealTargetSubmitted);
  const selecting =
    (state.phase === "SNIPE" && state.currentPlayerId === me) ||
    (state.phase === "PRIVATE_DEAL" && !offered && (iAmInitiator || (iAmTarget && !!state.dealInitiatorSubmitted)));

  const scene = `${state.phase}|${state.auctionCard?.cardId ?? ""}|${state.dealSetId}|${selecting}`;
  useEffect(() => { setPicked({}); }, [scene]);
  useEffect(() => { setPanel((p) => (p === "targets" ? null : p)); }, [state.phase, state.currentPlayerId]);

  const toggle = (d: Denom, up: boolean) => {
    if (!selecting) return;
    setPicked((p) => {
      const n = Math.max(0, Math.min(state.me.money[d] ?? 0, (p[d] ?? 0) + (up ? -1 : 1)));
      const next = { ...p }; if (n) next[d] = n; else delete next[d];
      return next;
    });
    navigator.vibrate?.(8);
  };

  // 下家坐右手边,依次向左
  const total = state.opponents.length + 1;
  const rivals = useMemo(
    () => [...state.opponents].sort((a, b) => ((a.playerId - me + total) % total) - ((b.playerId - me + total) % total)),
    [state.opponents, me, total],
  );
  const seats = SEATING[rivals.length] ?? SEATING[4];
  // 矮屏往上裁天花板(最多 38,再多名牌会出屏),高屏上下补色
  const roomY = stage.H <= ROOM_H ? Math.max(-38, -(ROOM_H - stage.H) * 0.6) : (stage.H - ROOM_H) * 0.6;
  const roomX = (stage.W - ROOM_W) / 2;

  const poseOf = (id: number): Pose => {
    if (state.phase === "GAME_OVER") return snap.gameOverScores?.[0]?.playerId === id ? "win" : "fold";
    if (winner === id) return "win";
    if (state.auctionCard && state.highestBid > 0 && state.highestBidder === id) return "bid";
    if (state.auctionCard && snap.passedIds.includes(id)) return "fold";
    return "idle";
  };
  const rivalLayer = (size: Size) => rivals.map((o, i) => seats[i].size === size && (
    <Rival key={o.playerId} id={o.playerId} seat={seats[i]} pose={poseOf(o.playerId)}
      lit={snap.currentBidderId === o.playerId || state.currentPlayerId === o.playerId || winner === o.playerId || state.highestBidder === o.playerId}
      off={snap.disconnectedIds.includes(o.playerId)} />
  ));

  const root: CSSProperties = {
    width: stage.W, height: stage.H,
    transform: stage.portrait
      ? `translateX(${window.innerWidth}px) rotate(90deg) scale(${stage.k})`
      : `scale(${stage.k})`,
  };

  return (
    <div className="pg">
      <div className="pg-stage" style={root}>
        <div className="pg-room" style={{ left: roomX, top: roomY }}>
          <img className="pg-px" src={asset("room")} width={ROOM_W} height={ROOM_H} alt="" draggable={false} />
          {rivalLayer("far")}
          <img className="pg-px" src={asset("table-far")} width={ROOM_W} height={ROOM_H} alt="" draggable={false} />
          {rivalLayer("near")}
          <img className="pg-px" src={asset("table-near")} width={ROOM_W} height={ROOM_H} alt="" draggable={false} />
          <TableTop snap={snap} onDetail={setDetail} />
          {rivals.map((o, i) => (
            <Plate key={o.playerId} o={o} seat={seats[i]} snap={snap}
              onOpen={() => setDetail({ title: `${o.playerName} 的古董`, cards: o.antiques })} />
          ))}
          {rivals.map((o, i) => <Callout key={o.playerId} id={o.playerId} seat={seats[i]} pose={poseOf(o.playerId)} state={state} />)}
        </div>

        <TopBar snap={snap} left={stage.left} right={stage.right} onLog={() => setPanel("log")} />
        {state.phase !== "GAME_OVER" && (
          <ActionBar snap={snap} picked={picked} selecting={selecting} offered={offered}
            onTargets={() => { client.getDealTargets(); setPanel("targets"); }} />
        )}
        <Hand snap={snap} picked={picked} selecting={selecting} onToggle={toggle}
          left={stage.left} right={stage.right} width={stage.W}
          onDetail={setDetail} onLog={() => setPanel("log")} onSkin={() => setPanel("skin")} />
        <Toasts banners={snap.banners} />

        {state.phase === "GAME_OVER" && <Results snap={snap} />}
        {panel === "log" && <LogPanel log={snap.log} onClose={() => setPanel(null)} />}
        {panel === "targets" && <Targets snap={snap} onClose={() => setPanel(null)} />}
        {panel === "skin" && (
          <Modal title="换个界面" onClose={() => setPanel(null)}>
            <div className="pg-row">
              {SKINS.map((s) => <Btn key={s} kind={s === "pixel" ? "gold" : "wood"} onClick={() => { setPanel(null); setSkin(s); }}>{SKIN_LABEL[s]}</Btn>)}
            </div>
          </Modal>
        )}
        {detail && <Detail {...detail} onClose={() => setDetail(null)} />}
        {snap.conn !== "connected" && state.phase !== "GAME_OVER" && (
          <div className="pg-mask"><div className="pg-panel pg-modal"><p>连接断开，正在自动重连…</p></div></div>
        )}
      </div>
    </div>
  );
}

/** 有人拿到古董时,得手姿势保持 2.6 秒 */
function useFlash(snap: Snapshot): number | null {
  const [id, setId] = useState<number | null>(null);
  const win = snap.lastWin;
  useEffect(() => {
    if (!win) return;
    setId(win.playerId);
    const t = window.setTimeout(() => setId(null), 2600);
    return () => clearTimeout(t);
  }, [win]);
  return id;
}

// ── 基础件 ──────────────────────────────────────────────────
function Btn({ kind = "wood", children, ...rest }: { kind?: "wood" | "gold" | "red"; children: ReactNode; disabled?: boolean; onClick?: () => void; className?: string }) {
  return <button {...rest} className={`pg-btn pg-btn-${kind} ${rest.className ?? ""}`}>{children}</button>;
}
function Modal({ title, wide, children, onClose }: { title: string; wide?: boolean; children: ReactNode; onClose: () => void }) {
  return (
    <div className="pg-mask" onClick={onClose}>
      <div className={`pg-panel pg-modal${wide ? " pg-modal-wide" : ""}`} onClick={(e) => e.stopPropagation()}>
        <header><h3>{title}</h3><button className="pg-close" onClick={onClose} aria-label="关闭">×</button></header>
        {children}
      </div>
    </div>
  );
}
function Antique({ card, large }: { card: Card; large?: boolean }) {
  const row = SET_ORDER.indexOf(card.setId), col = Number(card.cardId.slice(-2)) - 1;
  const w = large ? 64 : 44, h = large ? 64 : 34;
  return <span className="pg-px pg-antique" role="img" aria-label={card.cardName}
    style={{ width: w, height: h, backgroundImage: `url(${asset(large ? "antiques-l" : "antiques-s")})`, backgroundSize: `${w * 4}px ${h * 10}px`, backgroundPosition: `${-col * w}px ${-row * h}px` }} />;
}
function Pips({ n }: { n: number }) {
  return <span className="pg-pips">{[0, 1, 2, 3].map((i) => <i key={i} className={i < n ? "on" : ""} />)}</span>;
}
/** 按套系分组,分值高的在前 */
function groupSets(cards: Card[]) {
  const m = new Map<string, Card[]>();
  for (const c of cards) m.set(c.setId, [...(m.get(c.setId) ?? []), c]);
  return [...m.entries()].map(([setId, list]) => ({ setId, list, score: list[0].setScore })).sort((a, b) => b.score - a.score);
}

// ── 对手 ────────────────────────────────────────────────────
function spritePlace(id: number, seat: Seat, pose: Pose) {
  const mask = MASKS[id % MASKS.length], def = CHARS[mask], s = def[seat.size][pose];
  const flip = seat.face !== def.dir;
  const left = Math.round(seat.cx - (flip ? s.w - s.ax : s.ax)), top = seat.by - s.ay;
  return { mask, s, flip, left, top, padX: left + (flip ? s.w - (s.px ?? 0) : s.px ?? 0), padY: top + (s.py ?? 0) };
}
function Rival({ id, seat, pose, lit, off }: { id: number; seat: Seat; pose: Pose; lit: boolean; off: boolean }) {
  const p = spritePlace(id, seat, pose);
  // 四个姿势先一起载入,切换时不闪
  useEffect(() => {
    for (const q of ["idle", "bid", "fold", "win"]) new Image().src = asset(`${p.mask}-${q}-${seat.size}`);
  }, [p.mask, seat.size]);
  return (
    <div className={`pg-rival pg-rival-${pose}${lit ? " lit" : ""}${off ? " off" : ""}`} style={{ left: p.left, top: p.top, animationDelay: `${-id * 0.7}s` }}>
      <img key={pose} className="pg-px" src={asset(`${p.mask}-${pose}-${seat.size}`)} width={p.s.w} height={p.s.h} alt="" draggable={false}
        style={p.flip ? { transform: "scaleX(-1)" } : undefined} />
    </div>
  );
}
/** 叫价牌上的价格 / 「不跟」 */
function Callout({ id, seat, pose, state }: { id: number; seat: Seat; pose: Pose; state: GameStateView }) {
  if (pose === "bid") {
    const p = spritePlace(id, seat, "bid"), out = p.padX < seat.cx ? -12 : 12; // 往外挪一点,别挡脸
    return <b key={state.highestBid} className="pg-sign" style={{ left: p.padX + out, top: p.padY }}>{state.highestBid}</b>;
  }
  if (pose === "fold" && state.phase !== "GAME_OVER") {
    return <b className="pg-fold" style={{ left: seat.cx, top: seat.by - 34 }}>不跟</b>;
  }
  return null;
}
function Plate({ o, seat, snap, onOpen }: { o: Opponent; seat: Seat; snap: Snapshot; onOpen: () => void }) {
  const state = snap.state!, groups = groupSets(o.antiques);
  const turn = snap.currentBidderId === o.playerId;
  const actor = state.currentPlayerId === o.playerId && state.phase !== "GAME_OVER";
  const mini = groups.length > 5;
  return (
    <button className={`pg-panel pg-plate${turn ? " hot" : ""}`} style={{ left: seat.px, top: seat.py, width: seat.pw }} onClick={onOpen}>
      <span className="pg-plate-top">
        <span className="pg-plate-name">{o.playerName}</span>
        {snap.disconnectedIds.includes(o.playerId) ? <em className="off">掉线</em> : actor && <em title="拍卖人">拍</em>}
        <span className="pg-count"><i />×{o.handCount}</span>
      </span>
      <span className={`pg-chips${mini ? " mini" : ""}`}>
        {groups.length === 0 && <span className="pg-dim">还没有古董</span>}
        {groups.map((g) => (
          <span key={g.setId} className={`pg-chip${g.list.length >= 4 ? " done" : ""}`}>
            <b style={{ background: setOf(g.setId).color }}>{setOf(g.setId).glyph}</b><Pips n={g.list.length} />
          </span>
        ))}
      </span>
    </button>
  );
}

// ── 桌面中央 ────────────────────────────────────────────────
function TableTop({ snap, onDetail }: { snap: Snapshot; onDetail: (d: { title: string; cards: Card[] }) => void }) {
  const state = snap.state!, card = snap.snipePrompt?.card ?? state.auctionCard;
  const pile = state.deckSize > 0 && (
    <div className="pg-pile"><img className="pg-px" src={asset("pile")} width={49} height={26} alt="" /><span className="pg-out">牌堆 {state.deckSize}</span></div>
  );
  if (state.phase === "GAME_OVER") return null;

  if (state.phase === "PRIVATE_DEAL") {
    const info = setOf(state.dealSetId), n = state.dealOfferBillCount ?? 0;
    return (
      <>
        <div className="pg-stake">
          {state.dealInitiatorSubmitted
            ? <>
                <span className="pg-stake-cards" style={{ width: 30 + 11 * (Math.min(n, 10) - 1) }}>
                  {Array.from({ length: Math.min(n, 10) }, (_, i) => (
                    <img key={i} className="pg-px" src={asset("back")} width={30} height={42} alt="" style={{ left: i * 11, animationDelay: `${i * 70}ms` }} />
                  ))}
                </span>
                <span className="pg-out">{nameOf(state, state.dealInitiator)}{n === 0 ? "空手，没押钱" : <>押了 <b>{n}</b> 张</>}</span>
              </>
            : <span className="pg-out">等{nameOf(state, state.dealInitiator)}押钱…</span>}
        </div>
        <div className="pg-panel pg-lot">
          <strong>私盘争夺</strong>
          <span className="pg-lot-set"><b style={{ background: info.color }}>{info.glyph}</b>{info.name}</span>
        </div>
      </>
    );
  }
  if (!card) return <>{pile}<img className="pg-px pg-stand" src={asset("stand")} width={56} height={21} alt="" /></>;

  const info = setOf(card.setId);
  return (
    <>
      {pile}
      <img className="pg-px pg-stand" src={asset("stand")} width={56} height={21} alt="" />
      <button key={card.cardId} className="pg-item" onClick={() => onDetail({ title: card.cardName, cards: [card] })}><Antique card={card} large /></button>
      <div className="pg-panel pg-lot">
        <span className="pg-lot-set"><b style={{ background: info.color }}>{info.glyph}</b><strong>{card.cardName}</strong></span>
        <span className="pg-price"><i>{card.setScore}分</i>
          {state.highestBid > 0
            ? <><small>{state.phase === "SNIPE" ? "成交" : "最高"}</small><b key={state.highestBid}>{state.highestBid}</b></>
            : <small>还没人出价</small>}
        </span>
      </div>
    </>
  );
}

// ── 顶栏 / 操作条 ────────────────────────────────────────────
function TopBar({ snap, left, right, onLog }: { snap: Snapshot; left: number; right: number; onLog: () => void }) {
  const state = snap.state!, last = snap.log[snap.log.length - 1];
  const copy = () => {
    const done = () => client.toast(`房号 ${snap.roomCode}`);
    navigator.clipboard?.writeText(snap.roomCode ?? "").then(done, done);
  };
  return (
    <>
      <div className="pg-top" style={{ left: 5 + left }}>
        <button className="pg-panel" onClick={copy} aria-label={`房号 ${snap.roomCode}，点一下复制`}>{left > 15 ? "" : "房号 "}{snap.roomCode}</button>
        {state.silverIngotCount > 0 && (
          <span className="pg-panel pg-silver" title="白银加成"><i className="pg-px" style={{ backgroundImage: `url(${asset("bill-pics")})` }} />{state.silverIngotCount}/4</span>
        )}
      </div>
      {last && <button key={last.id} className={`pg-panel pg-news pg-${last.kind}`} style={{ right: 5 + right }} onClick={onLog}><span>{last.text}</span></button>}
    </>
  );
}

function ActionBar({ snap, picked, selecting, offered, onTargets }: {
  snap: Snapshot; picked: Money; selecting: boolean; offered: boolean; onTargets: () => void;
}) {
  const state = snap.state!, me = state.me.playerId, mine = state.currentPlayerId === me;
  const min = state.highestBid + 10;
  const [amount, setAmount] = useState(min);
  useEffect(() => { setAmount(min); }, [min, state.auctionCard?.cardId]);
  const sum = moneyTotal(picked), n = moneyCount(picked);
  const hint = (t: ReactNode) => <div className="pg-bar"><span className="pg-out">{t}</span></div>;

  if (state.phase === "SNIPE") {
    const need = snap.snipePrompt?.highestBid ?? state.highestBid, who = nameOf(state, snap.snipePrompt?.highestBidder ?? state.highestBidder);
    if (!mine) return hint(<>{nameOf(state, state.currentPlayerId)}在犹豫：截拍，还是放手…</>);
    return (
      <div className="pg-bar">
        <Btn kind="red" onClick={() => client.snipe(false)}>放手给{who}</Btn>
        <Btn kind="gold" disabled={!selecting || sum < need} onClick={() => client.snipe(true, picked)}>截拍 {sum}/{need}</Btn>
        <span className="pg-out pg-bar-note">点钞票凑够 {need} 可自己买下</span>
      </div>
    );
  }
  if (state.phase === "PRIVATE_DEAL") {
    const mineDeal = me === state.dealInitiator || me === state.dealTarget;
    if (selecting) {
      return (
        <div className="pg-bar">
          <span className="pg-out pg-bar-note">出钱多的赢，对方只看得到张数</span>
          <Btn kind="gold" onClick={() => client.submitOffer(picked)}>{me === state.dealInitiator ? "盖牌押注" : "盖牌还价"} {n}张 共{sum}</Btn>
        </div>
      );
    }
    if (mineDeal) return hint(offered ? "已盖牌，等对方…" : `等${nameOf(state, state.dealInitiator)}先押钱…`);
    return hint(<>{nameOf(state, state.dealInitiator)}和{nameOf(state, state.dealTarget)}正在私盘</>);
  }
  if (!state.auctionCard) {
    if (!mine) return hint(<>等{nameOf(state, state.currentPlayerId)}选择：开拍，还是私盘</>);
    return (
      <div className="pg-bar">
        {state.deckSize > 0 && <Btn kind="gold" onClick={() => client.startAuction()}>开拍下一张</Btn>}
        <Btn kind={state.deckSize > 0 ? "wood" : "gold"} onClick={onTargets}>发起私盘</Btn>
        {state.deckSize === 0 && <span className="pg-out pg-bar-note">牌堆空了，私盘决胜</span>}
      </div>
    );
  }
  if (snap.currentBidderId === me) {
    return (
      <div className="pg-bar">
        <Btn kind="red" className="w56" onClick={() => client.passBid()}>不跟</Btn>
        <Btn className="w38" disabled={amount - 10 < min} onClick={() => setAmount(amount - 10)}>-10</Btn>
        <b className="pg-panel pg-amount">{amount}</b>
        <Btn className="w38" onClick={() => setAmount(amount + 10)}>+10</Btn>
        <Btn className="w44" onClick={() => setAmount(amount + 100)}>+100</Btn>
        <Btn kind="gold" className="w88" onClick={() => client.placeBid(amount)}>出价 {amount}</Btn>
      </div>
    );
  }
  if (mine) return hint("你是拍卖人，看他们抢");
  if (snap.passedIds.includes(me)) return hint("你已退出这轮");
  return hint(snap.currentBidderId !== null ? <>等{nameOf(state, snap.currentBidderId)}出价…</> : "竞价中…");
}

// ── 我的手牌 ────────────────────────────────────────────────
function Hand({ snap, picked, selecting, onToggle, left, right, width, onDetail, onLog, onSkin }: {
  snap: Snapshot; picked: Money; selecting: boolean; onToggle: (d: Denom, up: boolean) => void;
  left: number; right: number; width: number;
  onDetail: (d: { title: string; cards: Card[] }) => void; onLog: () => void; onSkin: () => void;
}) {
  const state = snap.state!, m = state.me.money, me = state.me.playerId;
  const groups = groupSets(state.me.antiques);
  const bills = [...DENOMS].reverse().flatMap((d) => Array.from({ length: m[d] ?? 0 }, (_, idx) => ({ d, idx })));
  const hot = snap.currentBidderId === me || (state.currentPlayerId === me && !state.auctionCard) || selecting;

  // 两手牌共用中间的宽度:先压钞票的间距,再压古董的
  const x0 = 5 + left + 92, room = width - x0 - right - 62;
  const aFull = groups.length ? 53 + 54 * (groups.length - 1) : 0, gap = groups.length ? 8 : 0;
  // 压得再紧,每张也要露得出完整面值:三位数留 23,其余 17
  const tightStep = (d: Denom) => (d.length === 3 ? 23 : 17);
  const bMin = bills.length ? 37 + bills.slice(0, -1).reduce((s, b) => s + tightStep(b.d), 0) : 0, aMin = groups.length ? 53 + 22 * (groups.length - 1) : 0;
  const bWidth = Math.min(bills.length ? 37 + 35 * (bills.length - 1) : 0, Math.max(bMin, room - gap - aFull));
  const aWidth = Math.min(aFull, Math.max(aMin, room - gap - bWidth));
  const bFull = 37 + 35 * (bills.length - 1), loose = bFull > bMin ? (bWidth - bMin) / (bFull - bMin) : 1;
  const bLeft = bills.map(((x) => (b: { d: Denom }) => { const at = x; x += tightStep(b.d) + (35 - tightStep(b.d)) * loose; return at; })(0));
  const aStep = groups.length > 1 ? (aWidth - 53) / (groups.length - 1) : 0;
  const start = x0 + Math.max(0, (room - aWidth - gap - bWidth) / 2);

  return (
    <div className="pg-hand">
      <div className={`pg-panel pg-me${hot ? " hot" : ""}`} style={{ left: 5 + left }}>
        <img className="pg-px" src={asset(`${MASKS[me % MASKS.length]}-face`)} width={34} height={44} alt="" />
        <span><b>{hot ? "轮到你" : state.me.playerName}</b><i>共 {moneyTotal(m)}</i><i className="pg-dim">{moneyCount(m)} 张</i></span>
      </div>

      {groups.map((g, i) => {
        const info = setOf(g.setId), done = g.list.length >= 4;
        return (
          <button key={g.setId} className={`pg-stack${done ? " done" : ""}`} style={{ left: start + i * aStep, "--c": info.color } as CSSProperties}
            onClick={() => onDetail({ title: `${info.name} ${g.list.length}/4`, cards: g.list })}>
            <span className="pg-stack-art"><Antique card={g.list[g.list.length - 1]} /></span>
            <span className="pg-stack-name">{info.name}<Pips n={g.list.length} /></span>
          </button>
        );
      })}
      {groups.length === 0 && bills.length < 8 && <span className="pg-dim pg-none" style={{ left: x0 }}>还没有古董</span>}

      {bills.map((b, i) => {
        const up = b.idx < (picked[b.d] ?? 0), junk = b.d === "0";
        const seen = i < bills.length - 1 ? bLeft[i + 1] - bLeft[i] : 35, tight = seen < (b.d.length === 3 ? 34 : 29);
        return (
          <button key={`${b.d}-${b.idx}`} aria-pressed={up} aria-label={junk ? "废钞" : `${b.d} 元`}
            className={`pg-bill${up ? " up" : ""}${selecting ? " can" : ""}${junk ? " junk" : ""}${tight ? " tight" : ""}`}
            style={{ left: start + aWidth + gap + bLeft[i], "--c": BILL_COLOR[b.d] } as CSSProperties} onClick={() => onToggle(b.d, up)}>
            <b>{junk ? "废" : b.d}</b>
            <span>{junk ? "×" : <i className="pg-px" style={{ backgroundImage: `url(${asset("bill-pics")})`, backgroundPosition: `${-26 * BILL_PIC[b.d]}px 0` }} />}</span>
          </button>
        );
      })}

      <div className="pg-side" style={{ right: 5 + right }}>
        <Btn onClick={onLog}>消息</Btn>
        <Btn onClick={onSkin}>界面</Btn>
      </div>
    </div>
  );
}

// ── 弹层 ────────────────────────────────────────────────────
function Toasts({ banners }: { banners: BannerMsg[] }) {
  // 平局要重押,右上角放不下整句,也弹到中间
  const show = banners.filter((b) => (b.kind !== "info" && !b.text.startsWith("轮到你")) || b.text.startsWith("双方报价打平"));
  const b = show[show.length - 1];
  return b ? <div key={b.id} className={`pg-toast pg-${b.kind}`}>{b.text}</div> : null;
}
function LogPanel({ log, onClose }: { log: BannerMsg[]; onClose: () => void }) {
  return (
    <Modal title={`消息 ${log.length}`} wide onClose={onClose}>
      <div className="pg-scroll" ref={(el) => { if (el) el.scrollTop = el.scrollHeight; }}>
        {log.map((m) => <p key={m.id} className={`pg-${m.kind}`}>{m.text}</p>)}
      </div>
    </Modal>
  );
}
function Targets({ snap, onClose }: { snap: Snapshot; onClose: () => void }) {
  const state = snap.state!;
  return (
    <Modal title="找谁私盘？" wide onClose={onClose}>
      <div className="pg-scroll">
        {snap.dealTargets.length === 0 && <p>你和对手没有相同套系的古董，暂时换不了。</p>}
        {snap.dealTargets.map((t) => {
          const info = setOf(t.setId);
          return (
            <button key={`${t.setId}-${t.targetId}`} className="pg-target" onClick={() => { client.startDeal(t.targetId, t.setId); onClose(); }}>
              <img className="pg-px" src={asset(`${MASKS[t.targetId % MASKS.length]}-face`)} width={34} height={44} alt="" />
              <span>{nameOf(state, t.targetId)}</span>
              <span className="pg-lot-set"><b style={{ background: info.color }}>{info.glyph}</b>{info.name}</span>
              <em>赢家拿走 {t.tradeCount} 张</em>
            </button>
          );
        })}
      </div>
    </Modal>
  );
}
function Detail({ title, cards, onClose }: { title: string; cards: Card[]; onClose: () => void }) {
  return (
    <Modal title={title} wide onClose={onClose}>
      <div className="pg-scroll">
        {cards.length === 0 && <p>还没有古董。</p>}
        {groupSets(cards).flatMap((g) => g.list).map((c, i) => (
          <div key={`${c.cardId}-${i}`} className="pg-detail" style={{ "--c": setOf(c.setId).color } as CSSProperties}>
            <span className="pg-detail-art"><Antique card={c} large /></span>
            <span><strong>{c.cardName}</strong><small>{c.setName} · 整套 {c.setScore} 分</small><q>{c.flavorText}</q></span>
          </div>
        ))}
      </div>
    </Modal>
  );
}
function Results({ snap }: { snap: Snapshot }) {
  const scores = snap.gameOverScores ?? [];
  return (
    <div className="pg-panel pg-results">
      <h3>散场结算</h3>
      {scores.map((s, i) => (
        <div key={s.playerId} className={i === 0 ? "first" : ""}>
          <em>{i + 1}</em>
          <img className="pg-px" src={asset(`${MASKS[s.playerId % MASKS.length]}-face`)} width={34} height={22} alt="" />
          <span>{s.playerName}{s.playerId === snap.state!.me.playerId && "（你）"}</span>
          <b>{s.score}</b>
        </div>
      ))}
      <footer><small>总分 = 集齐套系分值之和 × 套数，现金不算</small><Btn kind="gold" onClick={() => client.leaveRoom()}>返回大厅</Btn></footer>
    </div>
  );
}
