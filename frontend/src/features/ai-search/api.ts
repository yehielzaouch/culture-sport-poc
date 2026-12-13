import { useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { request } from "../../lib/apiClient";
import type { Filters } from "../support-requests/types";

type Interpretation = {
  filters: Filters;
  provider: "keyword" | "openai";
  warnings: string[];
};

async function parse({ question, signal }: { question: string; signal: AbortSignal }) {
  const result = await request<Interpretation>("/ai/parse", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
    signal,
  });
  if (!result?.filters || !Object.values(result.filters).some((value) => value != null))
    throw new Error("Missing criteria");
  return result;
}

export function useSmartSearch(apply: (filters: Filters) => void) {
  const [question, setQuestion] = useState("");
  const active = useRef<AbortController | null>(null);
  const mutation = useMutation({ mutationFn: parse, retry: false, gcTime: 0 });
  function cancel(clear = false) {
    active.current?.abort();
    active.current = null;
    mutation.reset();
    if (clear) setQuestion("");
  }
  function submit() {
    if (active.current || !question.trim()) return;
    const controller = new AbortController();
    active.current = controller;
    mutation.mutate(
      { question: question.trim(), signal: controller.signal },
      {
        onSuccess: ({ filters }) => {
          if (!controller.signal.aborted) apply(filters);
        },
        onSettled: () => {
          if (active.current === controller) active.current = null;
        },
      },
    );
  }
  return {
    question,
    submit,
    cancel,
    edit(value: string) {
      cancel();
      setQuestion(value);
    },
    pending: mutation.isPending,
    provider: mutation.data?.provider,
    error: mutation.error,
    warning: mutation.data?.warnings.join(" "),
  };
}
