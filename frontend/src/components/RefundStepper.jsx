const STEPS = [
  { key: 'requested', label: 'Requested' },
  { key: 'processing', label: 'Processing' },
  { key: 'done', label: 'Done' },
];

function getStep(status) {
  if (!status) return 0;
  if (status === 'processed' || status === 'approved') return 2;
  if (status === 'rejected') return -1;
  return 1;
}

export default function RefundStepper({ refund }) {
  if (!refund) return null;
  const step = getStep(refund.status);
  return (
    <div>
      <div className="stepper">
        {STEPS.map((s, i) => {
          let cls = 'step';
          if (refund.status === 'rejected') cls += i === 2 ? ' rejected' : i <= 1 ? ' done' : '';
          else if (i < step) cls += ' done';
          else if (i === step) cls += ' active';
          return <div key={s.key} className={cls}>{s.label}</div>;
        })}
      </div>
      <p className="text-sm text-muted">
        Status: <strong>{refund.status.replace('_', ' ')}</strong> · Amount: ₹{refund.amount.toFixed(2)}
        {refund.status === 'pending_review' && ' (Under manual review)'}
      </p>
    </div>
  );
}
