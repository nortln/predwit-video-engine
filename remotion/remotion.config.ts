import { Config } from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(true);
// Optimized for 2-core / 8GB RAM hardware
Config.setConcurrency(1);
Config.setChromiumOpenGlRenderer('angle');
