import React from 'react';
import {AbsoluteFill, Audio, Img, interpolate, spring, staticFile, useCurrentFrame,
  useVideoConfig, Sequence, Easing} from 'remotion';

const CREAM = '#FDF9F6', BROWN = '#9D4401', INK = '#2B1A10', PEACH = '#F9E2D4';
const GREEN = '#2E8B3E', RED = '#C62828';

const fontCss = `
@font-face{font-family:P;font-weight:400;src:url(${staticFile('Poppins-Regular.ttf')})}
@font-face{font-family:P;font-weight:500;src:url(${staticFile('Poppins-Medium.ttf')})}
@font-face{font-family:P;font-weight:700;src:url(${staticFile('Poppins-Bold.ttf')})}`;

export const quizSchemaDefault = {
  word: 'empati',
  options: [['Birini sevimli bulmak', false], ['Kendini onun yerine koymak', true]] as [string, boolean][],
  meaningTitle: 'empati = duygudaşlık',
  meaningLines: ['Kendini başkasının yerine koyup', 'olaya onun gözünden bakmak.'],
  contrastLines: ['Birini sevimli bulmak ise', '“sempati”dir.'],
  commentPrompt: 'A mı, B mi? Yoruma yaz',
  cta: 'Takip et · her gün yeni bir kelime quizi',
};
type Props = typeof quizSchemaDefault;

const S = (s: number) => Math.round(s * 30);
const T_REVEAL = S(3.3), T_PANEL = S(4.4), T_CTA = S(6.4), BAR_IN = S(1.5), QUIZ_END = S(7.6);

export const Check: React.FC<{size: number; color?: string; bg: string; p?: number}> = ({size, bg, color = '#fff', p = 1}) => (
  <svg width={size} height={size} viewBox="0 0 100 100">
    <circle cx={50} cy={50} r={48} fill={bg} />
    <path d="M28 52 L44 67 L73 35" stroke={color} strokeWidth={10} fill="none" strokeLinecap="round"
      strokeLinejoin="round" strokeDasharray={80} strokeDashoffset={80 * (1 - p)} />
  </svg>
);
const Cross: React.FC<{size: number; bg: string}> = ({size, bg}) => (
  <svg width={size} height={size} viewBox="0 0 100 100">
    <circle cx={50} cy={50} r={48} fill={bg} />
    <path d="M34 34 L66 66 M66 34 L34 66" stroke="#fff" strokeWidth={10} strokeLinecap="round" />
  </svg>
);

export const AppBar: React.FC = () => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const p = spring({frame: f - BAR_IN, fps, config: {damping: 14, stiffness: 120}});
  return (
    <div style={{position: 'absolute', left: 40, right: 40, top: 40, height: 140,
      transform: `translateY(${interpolate(p, [0, 1], [-220, 0])}px)`, opacity: Math.min(1, p * 2),
      background: '#fff', borderRadius: 34, boxShadow: '0 10px 40px rgba(60,30,10,.14)',
      display: 'flex', alignItems: 'center', padding: '0 28px', gap: 24}}>
      <Img src={staticFile('app-icon.png')} style={{width: 96, height: 96, borderRadius: 22,
        border: '2px solid #eee'}} />
      <div style={{flex: 1}}>
        <div style={{fontWeight: 700, fontSize: 44, color: INK, lineHeight: 1.1}}>Nuancely</div>
        <div style={{fontSize: 28, color: '#6b5a4e', marginTop: 4}}>Günlük Kelime &amp; Quiz · App Store'da</div>
      </div>
      <div style={{background: BROWN, color: '#fff', fontWeight: 700, fontSize: 32, padding: '16px 32px',
        borderRadius: 999, transform: `scale(${1 + 0.06 * Math.sin(Math.max(0, f - BAR_IN - 20) / 6)})`}}>↓ İNDİR</div>
    </div>
  );
};

const Countdown: React.FC = () => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const R = 92, C = 2 * Math.PI * R;
  if (f >= T_REVEAL) {
    const p = spring({frame: f - T_REVEAL, fps, config: {damping: 10}});
    const draw = interpolate(f - T_REVEAL, [3, 14], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
    return <div style={{transform: `scale(${p})`}}><Check size={220} bg={GREEN} p={draw} /></div>;
  }
  const remain = 3 - f / T_REVEAL * 3;
  const n = Math.max(1, Math.ceil(remain));
  const local = (f % 33) / 33;
  return (
    <div style={{position: 'relative', width: 220, height: 220}}>
      <svg width={220} height={220} style={{position: 'absolute', transform: 'rotate(-90deg)'}}>
        <circle cx={110} cy={110} r={R} stroke={PEACH} strokeWidth={16} fill="none" />
        <circle cx={110} cy={110} r={R} stroke={BROWN} strokeWidth={16} fill="none" strokeLinecap="round"
          strokeDasharray={C} strokeDashoffset={C * (1 - remain / 3)} />
      </svg>
      <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontWeight: 700, fontSize: 130, color: INK, transform: `scale(${1.25 - 0.25 * Math.min(1, local * 4)})`}}>{n}</div>
    </div>
  );
};

const Option: React.FC<{label: string; text: string; ok: boolean; i: number}> = ({label, text, ok, i}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const r = spring({frame: f - T_REVEAL - i * 4, fps, config: {damping: 12}});
  const revealed = f >= T_REVEAL;
  const shake = revealed && !ok ? Math.sin((f - T_REVEAL) * 1.6) * 14 * Math.max(0, 1 - (f - T_REVEAL) / 14) : 0;
  const border = revealed ? (ok ? GREEN : RED) : '#eadfd7';
  const bg = revealed ? (ok ? '#E8F5EA' : '#FDECEC') : '#fff';
  return (
    <div style={{width: 820, height: 150, borderRadius: 32, border: `5px solid ${border}`, background: bg,
      display: 'flex', alignItems: 'center', padding: '0 34px', gap: 30, transform: `translateX(${shake}px) scale(${revealed ? 1 + 0.04 * Math.sin(r * Math.PI) : 1})`,
      boxShadow: '0 6px 20px rgba(60,30,10,.06)'}}>
      {revealed ? (ok ? <Check size={76} bg={GREEN} /> : <Cross size={76} bg={RED} />) :
        <div style={{width: 76, height: 76, borderRadius: 99, background: PEACH, color: BROWN, fontWeight: 700,
          fontSize: 40, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{label}</div>}
      <div style={{fontWeight: 700, fontSize: text.length > 22 ? 42 : 52, color: INK, whiteSpace: 'nowrap'}}>{text}</div>
    </div>
  );
};

const Panel: React.FC<Props> = (p) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const s = spring({frame: f - T_PANEL, fps, config: {damping: 16, stiffness: 110}});
  const line = (k: number) => interpolate(f - T_PANEL - 8 - k * 4, [0, 10], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const cta = spring({frame: f - T_CTA, fps, config: {damping: 9}});
  if (f < T_PANEL) return null;
  return (
    <div style={{position: 'absolute', left: 60, right: 60, bottom: 50, height: 780, background: BROWN,
      borderRadius: 48, padding: '64px 60px', color: '#fff', transform: `translateY(${(1 - s) * 900}px)`,
      boxShadow: '0 -10px 50px rgba(60,30,10,.25)'}}>
      <div style={{fontWeight: 700, fontSize: 66, opacity: line(0)}}>{p.meaningTitle}</div>
      <div style={{fontSize: 44, lineHeight: 1.35, marginTop: 24, opacity: line(1),
        transform: `translateY(${(1 - line(1)) * 20}px)`}}>{p.meaningLines.join(' ')}</div>
      <div style={{height: 3, background: 'rgba(255,255,255,.3)', margin: '40px 0', width: `${line(2) * 100}%`}} />
      <div style={{fontWeight: 700, fontSize: 44, lineHeight: 1.35, color: '#FFE1C9', opacity: line(3)}}>
        {p.contrastLines.join(' ')}</div>
      <div style={{marginTop: 50, display: 'flex', justifyContent: 'center', transform: `scale(${cta})`}}>
        <div style={{background: '#fff', color: BROWN, fontWeight: 700, fontSize: 34, padding: '20px 36px', whiteSpace: 'nowrap',
          borderRadius: 999}}>➕ {p.cta}</div>
      </div>
      <div style={{textAlign: 'center', fontWeight: 500, fontSize: 36, marginTop: 34, opacity: cta}}>@nuancely.app</div>
    </div>
  );
};

const QuizScene: React.FC<Props> = (p) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const bar = spring({frame: f - BAR_IN, fps, config: {damping: 14, stiffness: 120}});
  const scale = interpolate(bar, [0, 1], [1, 0.92]), dy = interpolate(bar, [0, 1], [0, 150]);
  const prompt = spring({frame: f - S(1.0), fps, config: {damping: 11}});
  const promptOut = f >= T_REVEAL ? interpolate(f - T_REVEAL, [0, 6], [1, 0], {extrapolateRight: 'clamp'}) : 1;
  const pulse = 1 + 0.015 * Math.sin(f / 5);
  return (
    <AbsoluteFill style={{background: CREAM}}>
      <AbsoluteFill style={{transform: `translateY(${dy}px) scale(${scale})`, transformOrigin: 'top center',
        alignItems: 'center', paddingTop: 220}}>
        <div style={{background: BROWN, color: '#fff', fontWeight: 700, fontSize: 32, letterSpacing: 1,
          padding: '12px 30px', borderRadius: 999}}>3 SANİYEN VAR</div>
        <div style={{fontWeight: 700, fontSize: 210, color: BROWN, lineHeight: 1.05, marginTop: 40,
          transform: `scale(${f < T_REVEAL ? pulse : 1})`}}>{p.word}</div>
        <div style={{fontWeight: 500, fontSize: 64, color: INK, marginTop: 10}}>ne demek?</div>
        <div style={{marginTop: 60, height: 220}}><Countdown /></div>
        <div style={{height: 90, marginTop: 20, display: 'flex', alignItems: 'center'}}>
          <div style={{background: PEACH, color: BROWN, fontWeight: 700, fontSize: 36, padding: '12px 34px',
            borderRadius: 999, transform: `scale(${prompt * promptOut})`}}>💬 {p.commentPrompt}</div>
        </div>
        <div style={{display: 'flex', flexDirection: 'column', gap: 32, marginTop: 30}}>
          {p.options.map(([t, ok], i) => <Option key={i} i={i} label={'AB'[i]} text={t} ok={ok} />)}
        </div>
      </AbsoluteFill>
      <Panel {...p} />
      <AppBar />
    </AbsoluteFill>
  );
};

export const Promo: React.FC<Props> = (p) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const icon = spring({frame: f, fps, config: {damping: 10}});
  const t = (d: number) => spring({frame: f - d, fps, config: {damping: 14}});
  const chips = ['Pratik: günde 10 saniye yeter', 'Kolay: tek parmakla oyna', 'İnternetsiz de çalışır'];
  const phoneY = interpolate(t(10), [0, 1], [400, 0]);
  return (
    <AbsoluteFill style={{background: CREAM, alignItems: 'center', paddingTop: 110}}>
      <Img src={staticFile('app-icon.png')} style={{width: 230, height: 230, borderRadius: 54,
        boxShadow: '0 20px 50px rgba(60,30,10,.18)', transform: `scale(${icon}) rotate(${(1 - icon) * -20}deg)`}} />
      <div style={{fontWeight: 700, fontSize: 96, color: INK, marginTop: 30, opacity: t(4)}}>Nuancely</div>
      <div style={{fontWeight: 500, fontSize: 40, color: BROWN, opacity: t(7)}}>Günlük Kelime &amp; Quiz · Mobil uygulama</div>
      <div style={{marginTop: 46, width: 400, height: 640, borderRadius: 60, background: '#1b120c', padding: 14,
        transform: `translateY(${phoneY}px) rotate(${interpolate(f, [0, 162], [-3, 3])}deg)`,
        boxShadow: '0 30px 60px rgba(60,30,10,.25)'}}>
        <div style={{width: '100%', height: '100%', borderRadius: 48, background: CREAM, padding: '60px 28px',
          display: 'flex', flexDirection: 'column', gap: 18}}>
          <div style={{fontSize: 22, color: '#8a776b'}}>Günün kelimesi</div>
          <div style={{fontWeight: 700, fontSize: 56, color: BROWN}}>{p.word}</div>
          <div style={{fontSize: 22, color: INK, lineHeight: 1.35}}>{p.meaningLines.join(' ')}</div>
          <div style={{background: BROWN, borderRadius: 24, padding: 20, marginTop: 14, display: 'flex',
            flexDirection: 'column', gap: 12}}>
            <div style={{color: '#fff', fontWeight: 700, fontSize: 22}}>Quiz · 3 saniyen var</div>
            {p.options.map(([o, ok], i) => (
              <div key={i} style={{background: f > 40 && ok ? '#E8F5EA' : '#fff', borderRadius: 14,
                padding: '12px 14px', fontSize: 18, fontWeight: 500, color: INK,
                border: f > 40 && ok ? `3px solid ${GREEN}` : '3px solid transparent'}}>{'AB'[i]}  {o}</div>))}
          </div>
        </div>
      </div>
      <div style={{position: 'absolute', bottom: 290, display: 'flex', flexDirection: 'column', gap: 16, alignItems: 'center'}}>
        {chips.map((c, i) => {
          const s = t(24 + i * 6);
          return <div key={c} style={{background: '#fff', borderRadius: 999, padding: '14px 30px 14px 18px',
            display: 'flex', alignItems: 'center', gap: 16, fontWeight: 700, fontSize: 38, color: INK,
            boxShadow: '0 6px 20px rgba(60,30,10,.1)', opacity: s, transform: `translateX(${(1 - s) * (i % 2 ? 300 : -300)}px)`}}>
            <Check size={50} bg={GREEN} />{c}</div>;
        })}
      </div>
      <div style={{position: 'absolute', bottom: 120, background: BROWN, color: '#fff', fontWeight: 700,
        fontSize: 46, padding: '26px 56px', borderRadius: 999, opacity: t(48),
        transform: `scale(${t(48) * (1 + 0.04 * Math.sin(Math.max(0, f - 60) / 5))})`}}>
        App Store'dan indir · bağlantı profilde</div>
    </AbsoluteFill>
  );
};

export const QuizReel: React.FC<Props> = (p) => {
  const f = useCurrentFrame();
  const fadeOut = interpolate(f, [QUIZ_END - 8, QUIZ_END], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{fontFamily: 'P', background: CREAM}}>
      <style>{fontCss}</style>
      <Audio src={staticFile('audio.m4a')} />
      <Sequence durationInFrames={QUIZ_END}><AbsoluteFill style={{opacity: fadeOut}}><QuizScene {...p} /></AbsoluteFill></Sequence>
      <Sequence from={QUIZ_END - 8}><AbsoluteFill style={{opacity: interpolate(f, [QUIZ_END - 8, QUIZ_END], [0, 1], {extrapolateRight: 'clamp'})}}><Promo {...p} /></AbsoluteFill></Sequence>
    </AbsoluteFill>
  );
};
