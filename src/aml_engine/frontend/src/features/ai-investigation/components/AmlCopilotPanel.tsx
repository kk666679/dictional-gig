import { useMemo, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Conversation, ConversationContent, ConversationEmptyState } from '@/components/ai-elements/conversation';
import { Message, MessageContent } from '@/components/ai-elements/message';
import { Reasoning, ReasoningContent, ReasoningTrigger } from '@/components/ai-elements/reasoning';
import { PromptInput, PromptInputTextarea, PromptInputSubmit } from '@/components/ai-elements/prompt-input';
import { Bot, FileWarning, ShieldCheck } from 'lucide-react';
import { mockNodes } from '@/features/transaction-graph/lib/mock-graph';

interface Props { selectedNodeId: string | null; }

type ChatMsg = { id: string; role: 'user' | 'assistant'; text: string; reasoning?: string };

function buildAnswer(question: string, nodeLabel: string, score: number) {
  const q = question.toLowerCase();
  const reasons = [
    `Entity ${nodeLabel} resolved to a composite risk score of ${score}/100.`,
    `Graph expansion (1-2 hops) surfaced shell-company layering and circular fund flows across AE -> VG -> IR corridors.`,
    `Sanctions screening: 1 potential match (name+jurisdiction) requires analyst confirmation; adverse media indicates trade-based ML exposure.`,
    `Beneficial ownership opacity is elevated (nested entities, nominee indicators). Transaction velocity and structuring patterns exceeded peer baseline.`,
  ];
  let answer = `Assessment for ${nodeLabel}: risk score ${score} (Critical). Primary drivers are sanctions/jurisdiction exposure, shell layering, and anomalous cross-border transfers. Recommended next steps: escalate to EDD, freeze outbound wires pending review, and draft SAR/STR with the cited transactions.`;
  if (q.includes('why') || q.includes('explain')) {
    answer = `Why ${nodeLabel} scores ${score}: (1) SAN/JUR indicators on linked counterparties (ORION TRADE DMCC, IR corridor), (2) Structuring + mule-account behavior on cash/crypto legs, (3) PEP proximity via ownership edge, (4) high-velocity round-tripping through shell entities. Confidence: high, based on graph + transaction aggregation.`;
  } else if (q.includes('sar') || q.includes('str')) {
    answer = `Draft SAR/STR summary: Subject ${nodeLabel} (Risk ${score}) conducted layered transfers totaling >$5.1M through high-risk corridors (AE/IR/VG) with shell counterparties and potential sanctions exposure. Pattern consistent with layering/structuring; recommend filing SAR and attaching transaction graph evidence (TX-88421, TX-88424, TX-88426).`;
  }
  return { answer, reasoning: reasons.join('\n') };
}

export function AmlCopilotPanel({ selectedNodeId }: Props) {
  const selected = useMemo(() => mockNodes.find((n) => n.id === (selectedNodeId || 'n-center')) ?? mockNodes[0], [selectedNodeId]);
  const d = selected.data;
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<ChatMsg[]>([
    { id: 'm1', role: 'assistant', text: `Monitoring ${d.label} (risk ${d.riskScore}). I can explain the score, expand the network, or draft a SAR narrative.`, reasoning: 'Initialized context from selected graph node.\nLoaded indicators: SAN, JUR, PEP, STRUCTURING, SAR, MULE.\nReady for analyst query.' },
  ]);

  const ask = (q: string) => {
    const question = q.trim();
    if (!question) return;
    const { answer, reasoning } = buildAnswer(question, d.label, d.riskScore);
    setMessages((m) => [
      ...m,
      { id: crypto.randomUUID(), role: 'user', text: question },
      { id: crypto.randomUUID(), role: 'assistant', text: answer, reasoning },
    ]);
    setInput('');
  };

  return (
    <Card className="bg-[#101a2b]/80 border-slate-700/60 backdrop-blur h-full flex flex-col min-h-0">
      <CardHeader className="py-3 px-4 border-b border-slate-700/60">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2 min-w-0">
            <div className="h-7 w-7 rounded-md bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center shrink-0"><Bot size={15} className="text-cyan-300" /></div>
            <div className="min-w-0">
              <CardTitle className="text-xs font-semibold tracking-wider text-slate-100">MAIA AML INVESTIGATOR</CardTitle>
              <div className="text-[10px] text-slate-400">Graph-aware copilot · evidence-linked</div>
            </div>
          </div>
          <Badge variant="outline" className="text-[10px] border-red-500/40 text-red-300 shrink-0">Risk {d.riskScore}</Badge>
        </div>
        <div className="mt-2 flex flex-wrap gap-1.5">
          <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700 max-w-full truncate">Context: {d.label}</span>
          {d.indicators.slice(0,4).map((ind) => <span key={ind} className="text-[10px] px-2 py-0.5 rounded bg-red-500/10 text-red-200 border border-red-500/20">{ind}</span>)}
        </div>
      </CardHeader>
      <CardContent className="p-0 flex-1 min-h-0 flex flex-col">
        <Conversation className="flex-1 min-h-0">
          <ConversationContent className="p-3 gap-3">
            {messages.length === 0 ? <ConversationEmptyState title="No investigation yet" /> : messages.map((m) => (
              <div key={m.id}>
                {m.role === 'assistant' && m.reasoning && (
                  <Reasoning className="mb-2" defaultOpen={m.id === 'm1'}>
                    <ReasoningTrigger className="text-[11px] text-slate-400" />
                    <ReasoningContent className="text-[11px] text-slate-400 whitespace-pre-wrap">{m.reasoning}</ReasoningContent>
                  </Reasoning>
                )}
                <Message from={m.role}>
                  <MessageContent className={m.role === 'assistant' ? 'bg-transparent p-0 text-[12px] leading-relaxed text-slate-200 break-words' : 'text-[12px] break-words'}>
                    {m.text}
                  </MessageContent>
                </Message>
              </div>
            ))}
          </ConversationContent>
        </Conversation>
        <div className="p-3 border-t border-slate-700/60 space-y-2">
          <div className="flex flex-wrap gap-1.5">
            {['Why is this entity high risk?', 'Draft SAR narrative', 'Show sanctions exposure'].map((s) => (
              <button key={s} onClick={() => ask(s)} className="text-[10px] px-2 py-1 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 text-left">{s}</button>
            ))}
          </div>
          <PromptInput onSubmit={() => { ask(input); }} className="border-slate-700 bg-[#0a1220]">
            <PromptInputTextarea value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask MAIA about this entity, flow, or alert..." className="text-xs min-h-[44px]" />
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-2 pt-0">
              <div className="flex gap-1 flex-wrap">
                <Button type="button" size="sm" variant="ghost" className="h-7 text-[10px] text-slate-300 px-2" onClick={() => ask('Escalate to EDD and list required documents.')}><ShieldCheck size={12} className="mr-1"/>Escalate EDD</Button>
                <Button type="button" size="sm" variant="ghost" className="h-7 text-[10px] text-slate-300 px-2" onClick={() => ask('Draft SAR narrative')}><FileWarning size={12} className="mr-1"/>Draft SAR</Button>
              </div>
              <PromptInputSubmit status="ready" className="h-7 self-end sm:self-auto" />
            </div>
          </PromptInput>
        </div>
      </CardContent>
    </Card>
  );
}
