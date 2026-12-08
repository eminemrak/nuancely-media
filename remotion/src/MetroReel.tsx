import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, interpolate, spring, staticFile, useCurrentFrame,
  useVideoConfig, Sequence} from 'remotion';
import {AppBar, Check, Promo, quizSchemaDefault} from './QuizReel';

const CREAM = '#FDF9F6', BROWN = '#9D4401', INK = '#2B1A10', PEACH = '#F9E2D4', GREEN = '#2E8B3E';
const fontCss = `
@font-face{font-family:P;font-weight:400;src:url(${staticFile('Poppins-Regular.ttf')})}
@font-face{font-family:P;font-weight:500;src:url(${staticFile('Poppins-Medium.ttf')})}
@font-face{font-family:P;font-weight:700;src:url(${staticFile('Poppins-Bold.ttf')})}`;

export const CLIP = 240, SCREEN = 165, PROMO = 162;
export const METRO_TOTAL = CLIP + SCREEN + PROMO - 10;
export const TAP_AT = CLIP + 70; // frame of the tap in the screen scene

const Caption: React.FC<{text: string; from: number; to: number}> = ({text, from, to}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  if (f < from || f > to) return null;
  const s = from === 0 ? 1 : spring({frame: f - from, fps, config: {damping: 12}});
  const out = interpolate(f, [to - 6, to], [1, 0], {extrapolateLeft: 'clamp'});
  return <div style={{position: 'absolute', left: 70, right: 70, top: 300, textAlign: 'center',
    transform: `scale(${s})`, opacity: out}}>
    <span style={{background: '#fff', color: INK, fontWeight: 700, fontSize: 64, lineHeight: 1.45,
      padding: '6px 26px', borderRadius: 22, boxDecorationBreak: 'clone', WebkitBoxDecorationBreak: 'clone',
      boxShadow: '0 8px 30px rgba(0,0,0,.25)'}}>{text}</span></div>;
};

const Screen: React.FC = () => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const tap = TAP_AT - CLIP;
  const zoom = spring({frame: f, fps, config: {damping: 15, stiffness: 90}});
  const revealed = f >= tap + 4;
  const pop = spring({frame: f - tap - 4, fps, config: {damping: 9}});
  const finger = interpolate(f, [tap - 25, tap], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const press = f >= tap && f < tap + 6 ? 0.85 : 1;
  const opt = (t: string, ok: boolean, i: number) => {
    const on = revealed && ok, off = revealed && !ok;
    return <div key={i} style={{borderRadius: 30, padding: '40px 36px', fontSize: 52, fontWeight: 700, color: INK,
      background: on ? '#E8F5EA' : '#fff', border: `5px solid ${on ? GREEN : off ? '#eee' : '#eadfd7'}`,
      opacity: off ? 0.5 : 1, display: 'flex', alignItems: 'center', gap: 24,
      transform: on ? `scale(${1 + 0.05 * Math.sin(Math.min(1, pop) * Math.PI)})` : undefined}}>
      {on ? <Check size={64} bg={GREEN} /> : <span style={{width: 64, height: 64, borderRadius: 99, background: PEACH,
        color: BROWN, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', fontSize: 34}}>{'AB'[i]}</span>}
      {t}</div>;
  };
  return (
    <AbsoluteFill style={{background: '#14100d', alignItems: 'center', justifyContent: 'center'}}>
      <div style={{width: 900, height: 1780, borderRadius: 110, background: '#0c0907', padding: 22,
        transform: `scale(${interpolate(zoom, [0, 1], [0.5, 0.86])}) translateY(${interpolate(zoom, [0, 1], [300, 110])}px)`,
        boxShadow: '0 40px 80px rgba(0,0,0,.5)'}}>
        <div style={{width: '100%', height: '100%', borderRadius: 90, background: CREAM, padding: '110px 60px',
          display: 'flex', flexDirection: 'column', gap: 34, position: 'relative', overflow: 'hidden'}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 20}}>
            <Img src={staticFile('app-icon.png')} style={{width: 80, height: 80, borderRadius: 20}} />
            <div style={{fontWeight: 700, fontSize: 40, color: INK, flex: 1}}>Hızlı pratik</div>
            <div style={{background: PEACH, color: BROWN, fontWeight: 700, fontSize: 32, padding: '10px 24px',
              borderRadius: 999}}>🔥 {revealed ? 8 : 7}</div>
          </div>
          <div style={{height: 14, background: PEACH, borderRadius: 99}}>
            <div style={{height: '100%', width: `${revealed ? 80 : 70}%`, background: BROWN, borderRadius: 99}} /></div>
          <div style={{fontSize: 42, color: '#8a776b', marginTop: 60}}>Bu kelime ne demek?</div>
          <div style={{fontWeight: 700, fontSize: 190, color: BROWN, lineHeight: 1}}>itina</div>
          <div style={{display: 'flex', flexDirection: 'column', gap: 34, marginTop: 50}}>
            {opt('İtiraz etmek', false, 0)}{opt('Özen, dikkat', true, 1)}
          </div>
          {revealed && <div style={{marginTop: 30, background: BROWN, color: '#fff', borderRadius: 34, padding: 36,
            transform: `translateY(${(1 - Math.min(1, pop)) * 200}px)`, opacity: Math.min(1, pop)}}>
            <div style={{fontWeight: 700, fontSize: 48}}>Doğru! 🎉</div>
            <div style={{fontSize: 36, marginTop: 10}}>“Kitaplarını itinayla sakladı.”</div></div>}
          <div style={{position: 'absolute', left: 0, right: 0, bottom: 90, display: 'flex', justifyContent: 'center', gap: 20}}>
            {['📶 İnternetsiz', '👆 Tek parmakla'].map(t => <div key={t} style={{background: '#fff', border: '3px solid #eadfd7',
              borderRadius: 999, padding: '16px 30px', fontSize: 36, fontWeight: 700, color: BROWN}}>{t}</div>)}
          </div>
          <div style={{position: 'absolute', left: 520, top: 860, width: 130, height: 130, borderRadius: 99,
            background: 'rgba(157,68,1,.28)', border: '6px solid rgba(255,255,255,.9)',
            opacity: finger * (revealed ? interpolate(f, [tap + 4, tap + 14], [1, 0], {extrapolateRight: 'clamp'}) : 1),
            transform: `translate(${(1 - finger) * 120}px, ${(1 - finger) * 260}px) scale(${press})`}} />
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const MetroReel: React.FC = () => {
  const f = useCurrentFrame();
  const flash = interpolate(f, [CLIP - 6, CLIP, CLIP + 6], [0, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const p = {...quizSchemaDefault, word: 'itina', meaningLines: ['Özen, dikkat.'],
    options: [['İtiraz etmek', false], ['Özen, dikkat', true]] as [string, boolean][]};
  return (
    <AbsoluteFill style={{fontFamily: 'P', background: '#000'}}>
      <style>{fontCss}</style>
      <Sequence durationInFrames={CLIP}>
        <AbsoluteFill style={{transform: `scale(${interpolate(f, [CLIP - 20, CLIP], [1, 1.5], {extrapolateLeft: 'clamp'})})`}}>
          <OffthreadVideo src={staticFile('metro.mp4')} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
        </AbsoluteFill>
        <Caption text="Metroda internet yok, sıkıldın mı?" from={0} to={110} />
        <Caption text="Tek parmakla 10 saniyelik kelime pratiği" from={120} to={CLIP} />
      </Sequence>
      <Sequence from={CLIP} durationInFrames={SCREEN}><Screen /></Sequence>
      <Sequence from={CLIP + SCREEN - 10}>
        <AbsoluteFill style={{opacity: interpolate(f, [CLIP + SCREEN - 10, CLIP + SCREEN], [0, 1], {extrapolateRight: 'clamp'})}}>
          <Promo {...p} /></AbsoluteFill></Sequence>
      {f < CLIP + SCREEN && <AppBar />}
      <AbsoluteFill style={{background: '#fff', opacity: flash, pointerEvents: 'none'}} />
    </AbsoluteFill>
  );
};
