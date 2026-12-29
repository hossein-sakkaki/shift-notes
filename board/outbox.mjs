// Keep exactly one unconfirmed note in this tab. A reload never sends a POST.
const key = "shift-notes.pending.v1";

export function outbox(storage, makeID = () => crypto.randomUUID()) {
  const read = () => {
    const value = storage.getItem(key);
    if (value === null) return null;
    const item = JSON.parse(value);
    if (
      !item ||
      typeof item.body !== "string" ||
      !item.body.trim() ||
      typeof item.token !== "string" ||
      !item.token
    ) {
      throw new Error("Invalid pending note");
    }
    return { body: item.body, token: item.token };
  };

  function stage(text) {
    const body = text.trim();
    if (!body || body.length > 300) throw new Error("Invalid note");
    const previous = read();
    if (previous) {
      if (body !== previous.body) throw new Error("Resolve the previous note first");
      return previous;
    }
    const item = { body, token: makeID() };
    storage.setItem(key, JSON.stringify(item));
    return item;
  }

  function clear(token) {
    if (read()?.token === token) storage.removeItem(key);
  }

  return { read, stage, clear };
}
