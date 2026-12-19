import React from 'react';
import { Composition } from 'remotion';
import { DESIGN_SYSTEM, VideoCompositionProps } from './theme/designSystem';
import { SportsIntelligence } from './compositions/SportsIntelligence';
import { StatisticalDiscovery } from './compositions/StatisticalDiscovery';
import { SportsStorytelling } from './compositions/SportsStorytelling';
import { ProductDemo } from './compositions/ProductDemo';
import { DailyBriefing } from './compositions/DailyBriefing';

const defaultProps: VideoCompositionProps = {
  title: 'Predwit Sports Intelligence',
  hook: 'Here is what the numbers show before kickoff.',
  formatType: 'sports_intelligence',
  sport: 'football',
  durationSec: 25,
  timedSegments: [
    {
      id: 'hook',
      text: 'Here is what the numbers show before kickoff.',
      start_sec: 0.4,
      end_sec: 3.4,
      duration_sec: 3.0,
    },
  ],
  keyStats: [{ label: 'Model Confidence', value: '74%', accent: true }],
  payload: {
    match: {
      home_team: 'Home FC',
      away_team: 'Away FC',
      league: 'Premier League',
      prediction: { winner_confidence: 74 },
      implied_probabilities: { home_pct: 61.5 },
    },
  },
};

const calcMeta = ({ props }: { props: VideoCompositionProps }) => {
  const sec = Math.min(60, Math.max(15, props.durationSec || 25));
  return {
    durationInFrames: Math.round(sec * DESIGN_SYSTEM.fps),
    fps: DESIGN_SYSTEM.fps,
    width: DESIGN_SYSTEM.width,
    height: DESIGN_SYSTEM.height,
  };
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="SportsIntelligence"
        component={SportsIntelligence as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={750}
        fps={DESIGN_SYSTEM.fps}
        width={DESIGN_SYSTEM.width}
        height={DESIGN_SYSTEM.height}
        defaultProps={defaultProps as unknown as Record<string, unknown>}
        calculateMetadata={calcMeta as any}
      />
      <Composition
        id="StatisticalDiscovery"
        component={StatisticalDiscovery as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={750}
        fps={DESIGN_SYSTEM.fps}
        width={DESIGN_SYSTEM.width}
        height={DESIGN_SYSTEM.height}
        defaultProps={defaultProps as unknown as Record<string, unknown>}
        calculateMetadata={calcMeta as any}
      />
      <Composition
        id="SportsStorytelling"
        component={SportsStorytelling as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={750}
        fps={DESIGN_SYSTEM.fps}
        width={DESIGN_SYSTEM.width}
        height={DESIGN_SYSTEM.height}
        defaultProps={defaultProps as unknown as Record<string, unknown>}
        calculateMetadata={calcMeta as any}
      />
      <Composition
        id="ProductDemo"
        component={ProductDemo as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={750}
        fps={DESIGN_SYSTEM.fps}
        width={DESIGN_SYSTEM.width}
        height={DESIGN_SYSTEM.height}
        defaultProps={defaultProps as unknown as Record<string, unknown>}
        calculateMetadata={calcMeta as any}
      />
      <Composition
        id="DailyBriefing"
        component={DailyBriefing as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={750}
        fps={DESIGN_SYSTEM.fps}
        width={DESIGN_SYSTEM.width}
        height={DESIGN_SYSTEM.height}
        defaultProps={defaultProps as unknown as Record<string, unknown>}
        calculateMetadata={calcMeta as any}
      />
    </>
  );
};
