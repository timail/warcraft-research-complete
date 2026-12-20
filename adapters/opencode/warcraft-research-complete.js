// Managed by warcraft-research-complete (Babylon Mode) — OpenCode v1 & v2 plugin.
// Auto-loaded from ~/.config/opencode/plugins/warcraft-research-complete.js
import { spawn } from "node:child_process";

const PYTHON_BIN = "__WRC_PYTHON_BIN__";
const PLAY_SCRIPT = "__WRC_PLAY_SCRIPT__";
const MAX_TRACKED = 500;
const sessions = new Map();

function remember(id, patch) {
  if (!id) return;
  const prev = sessions.get(id) || {};
  const next = { ...prev };
  if (patch && typeof patch === "object") {
    if (patch.parentID !== undefined) next.hasParent = Boolean(patch.parentID);
    if (typeof patch.title === "string") {
      // Store only booleans in RAM — never retain raw user session titles
      next.titleChecked = true;
      next.isT3Title = patch.title.startsWith("T3 Code ");
      next.hasNonEmptyTitle = patch.title.length > 0;
    }
    if (patch.deleted !== undefined) next.deleted = Boolean(patch.deleted);
  }
  // True LRU: refresh existing key position so long-lived sessions aren't evicted by short helper sessions
  if (sessions.has(id)) {
    sessions.delete(id);
  } else if (sessions.size >= MAX_TRACKED) {
    const oldest = sessions.keys().next().value;
    if (oldest !== undefined) sessions.delete(oldest);
  }
  sessions.set(id, next);
}

function spawnPlay(bin, isSubagent) {
  try {
    const args = ["-S", "-B", PLAY_SCRIPT, "--source", "opencode", "--wrc-managed"];
    if (isSubagent) args.push("--subagent");
    const child = spawn(bin, args, {
      detached: true,
      stdio: "ignore",
      windowsHide: true,
    });
    child.on("error", (err) => {
      if (err && err.code === "ENOENT" && bin !== "python3") {
        spawnPlay("python3", isSubagent);
      }
    });
    child.unref();
  } catch {
    // Fail open: never interfere with OpenCode sessions.
  }
}

async function handleCompletion(sessionID, fetchMeta) {
  if (!sessionID) return;
  let meta = sessions.get(sessionID);
  if ((!meta || !meta.titleChecked) && typeof fetchMeta === "function") {
    try {
      const fetched = await fetchMeta(sessionID);
      if (fetched && typeof fetched === "object") {
        remember(sessionID, { parentID: fetched.parentID, title: fetched.title });
        meta = sessions.get(sessionID);
      }
    } catch {
      meta = sessions.get(sessionID);
    }
  }
  if (meta) {
    if (meta.isT3Title) return;
    if (meta.deleted && !meta.hasNonEmptyTitle) return;
    spawnPlay(PYTHON_BIN, Boolean(meta.hasParent));
    return;
  }
  // Pre-existing standalone session before plugin load when session.get is unavailable: fail open
  spawnPlay(PYTHON_BIN, false);
}

export default {
  id: "warcraft-research-complete",

  // OpenCode v1.x lifecycle plugin hook
  async server({ client }) {
    return {
      async event({ event }) {
        const p = event?.properties;
        const type = event?.type;
        if ((type === "session.created" || type === "session.updated") && p?.info?.id) {
          remember(p.info.id, { parentID: p.info.parentID, title: p.info.title });
        } else if (type === "session.deleted") {
          const id = p?.info?.id ?? p?.sessionID;
          // Tombstone instead of deleting so fast T3 Code title-gen deletions never race completion.
          if (id) remember(id, { parentID: p?.info?.parentID, title: p?.info?.title, deleted: true });
        } else if (type === "session.idle") {
          await handleCompletion(p?.sessionID, async (id) => {
            const res = await client?.session?.get?.({
              sessionID: id,
              path: { id, sessionID: id },
            });
            const data = res?.data ?? res;
            return data && typeof data === "object" && (data.id || typeof data.title === "string") ? data : undefined;
          });
        }
      },
    };
  },

  // OpenCode v2.x lifecycle plugin hook
  setup(ctx) {
    const controller = new AbortController();
    void (async () => {
      try {
        const sub = await ctx?.event?.subscribe?.({ signal: controller.signal });
        const stream = sub && typeof sub[Symbol.asyncIterator] === "function" ? sub : sub?.stream;
        if (!stream || typeof stream[Symbol.asyncIterator] !== "function") return;
        for await (const e of stream) {
          const d = e?.data ?? e?.properties;
          const type = e?.type;
          const id = d?.sessionID ?? d?.info?.id;
          if (type === "session.created" || type === "session.forked") {
            remember(id, {
              parentID: d?.parentID ?? d?.info?.parentID,
              title: d?.title ?? d?.info?.title,
            });
          } else if (type === "session.renamed" && id) {
            remember(id, { title: d?.title ?? d?.info?.title });
          } else if (type === "session.deleted" && id) {
            remember(id, {
              parentID: d?.parentID ?? d?.info?.parentID,
              title: d?.title ?? d?.info?.title,
              deleted: true,
            });
          } else if (type === "session.execution.succeeded" && id) {
            void handleCompletion(id, async (sessionID) => {
              const res = await ctx?.session?.get?.({ sessionID });
              const data = res?.data ?? res;
              return data && typeof data === "object" ? data : undefined;
            });
          }
        }
      } catch {
        // Ignore abort / stream shutdown errors cleanly.
      }
    })();
    return () => controller.abort();
  },
};
