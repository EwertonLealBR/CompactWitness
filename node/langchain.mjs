import { AIMessage, HumanMessage, SystemMessage, trimMessages } from '@langchain/core/messages';
import { audit } from './audit.mjs';
import assert from 'node:assert/strict';

const marker = '[[idioma=português]]';
const rules = [marker, {role: 'system', marker, match: 'exact'}];
for (const includeSystem of [false, true]) {
  const messages = [new SystemMessage(marker), new HumanMessage('Review'),
    new AIMessage('Obsolete: ' + marker), new HumanMessage('Next')];
  const result = await audit(messages, [4, 3, 2], (current, maxTokens) =>
    trimMessages(current, {strategy: 'last', maxTokens, includeSystem,
      tokenCounter: batch => batch.length}), rules);
  assert.deepEqual(result.events, includeSystem ? [] : [{step: 2, rule: 2, state: 'lost'}]);
  console.log({includeSystem, ...result});
}
