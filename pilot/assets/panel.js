const historyLog = document.querySelector('#history');
const form = document.querySelector('#ask');
const question = form.elements.question;
const send = form.querySelector('.composer button');
const suggestions = document.querySelector('#suggestions');
const details = form.querySelector('details');
let retry;

function bubble(text, visitor = false) {
  const p = document.createElement('p');
  p.textContent = text;
  if (visitor) p.className = 'visitor';
  historyLog.append(p);
  historyLog.scrollTop = historyLog.scrollHeight;
  return p;
}

suggestions.addEventListener('click', event => {
  if (event.target.tagName !== 'BUTTON' || send.disabled) return;
  question.value = event.target.textContent;
  form.requestSubmit(send);
});

form.addEventListener('submit', async event => {
  event.preventDefault();
  const handoff = event.submitter?.hasAttribute('formaction');
  const url = handoff ? event.submitter.formAction : form.action;
  const text = handoff ? 'I want to talk to a human' : question.value.trim();
  if (!text || send.disabled) return;
  const contact = details.open ? form.elements.contact.value.trim() : '';
  // If a save succeeded but its response was lost, resubmission must not queue twice.
  if (!retry || retry.question !== text || retry.contact !== contact) {
    retry = {question: text, business_id: form.dataset.business, contact, request_id: crypto.randomUUID()};
  }
  suggestions.remove();
  form.querySelectorAll('button').forEach(button => { button.disabled = true; });
  if (!handoff) question.value = '';
  bubble(text, true);
  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(retry),
      signal: AbortSignal.timeout(8000),
    });
    const result = await response.json();
    if (!response.ok) {
      bubble(result.error || 'Request not confirmed.');
      if (!handoff && !question.value) question.value = text;
      return;
    }
    retry = null;
    const reply = bubble(result.answer);
    if (result.greeting) historyLog.append(suggestions);
    if (result.source || result.contact_url) {
      const link = document.createElement('a');
      link.href = result.contact_url || result.source;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.textContent = result.contact_url ? 'Contact the business ↗' : 'View source ↗';
      reply.append(link);
    }
    if (result.queued) {
      details.open = false;
      form.elements.contact.value = '';
    }
  } catch {
    bubble('I couldn’t confirm that request. Please retry or use the direct contact link.');
    if (!handoff && !question.value) question.value = text;
  } finally {
    form.querySelectorAll('button').forEach(button => { button.disabled = false; });
    historyLog.scrollTop = historyLog.scrollHeight;
    question.focus({preventScroll: true});
  }
});
