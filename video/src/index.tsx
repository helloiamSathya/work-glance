import React from 'react';
import {Composition, registerRoot} from 'remotion';
import cues from './cues.json';
import {Film} from './film';
import launch from './launch.json';
import {Launch} from './launch';

const FPS = 30;
registerRoot(() => (
  <>
    <Composition id="Wide" component={Film} width={1920} height={1080} fps={FPS} durationInFrames={cues.seconds * FPS} />
    <Composition id="Vertical" component={Film} width={1080} height={1920} fps={FPS} durationInFrames={cues.seconds * FPS} />
    <Composition id="LaunchWide" component={Launch} width={1920} height={1080} fps={60} durationInFrames={launch.seconds * 60} />
    <Composition id="LaunchVertical" component={Launch} width={1080} height={1920} fps={60} durationInFrames={launch.seconds * 60} />
  </>
));
