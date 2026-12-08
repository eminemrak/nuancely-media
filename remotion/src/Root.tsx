import React from 'react';
import {Composition} from 'remotion';
import {QuizReel, quizSchemaDefault} from './QuizReel';
import {MetroReel, METRO_TOTAL} from './MetroReel';
export const Root: React.FC = () => (
  <>
  <Composition id="MetroReel" component={MetroReel} durationInFrames={METRO_TOTAL} fps={30} width={1080} height={1920} />
  <Composition id="QuizReel" component={QuizReel} durationInFrames={390} fps={30}
    width={1080} height={1920} defaultProps={quizSchemaDefault} />
  </>
);
