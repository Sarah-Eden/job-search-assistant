import { useForm } from "react-hook-form";
import InputWrapper, { inputStyle } from "../InputWrapper";
import { addPrompt, getPrompts, activatePrompt } from "@/api";
import { useEffect, useState } from "react";
import type { PromptRecord } from "@/types";
import { Button } from "@base-ui/react";

export default function PromptForm() {
  const {
    register,
    handleSubmit,
    reset,
    formState: { isDirty, isSubmitting },
  } = useForm({ defaultValues: { content: "" } });
  const [prompts, setPrompts] = useState<PromptRecord[]>([]);
  const [displayedPromptId, setDisplayedPromptId] = useState<number | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);

  function confirmDiscardChanges(): boolean {
    return !isDirty || window.confirm("Discard unsaved changes?");
  }

  async function handleSetPrompts() {
    try {
      const data = await getPrompts();
      setPrompts(data);
      const activePrompt = data.find((prompt) => prompt.is_active);
      setDisplayedPromptId(activePrompt?.id ?? null);
      reset({ content: activePrompt?.content ?? "" });
    } catch (error) {
      setError(
        error instanceof Error ? error.message : "An unknown error occurred",
      );
      console.error(error);
    }
  }

  useEffect(() => {
    handleSetPrompts();
  }, []);

  async function onSubmit({ content }: { content: string }) {
    setError(null);
    if (!content.trim()) {
      setError("Prompt text is required.");
      return;
    }

    try {
      await addPrompt(content);
      await handleSetPrompts();
    } catch (error) {
      setError(
        error instanceof Error ? error.message : "An unknown error occurred",
      );
      console.error(error);
    }
  }

  function handleViewPrompt(prompt: PromptRecord) {
    if (!confirmDiscardChanges()) return;
    reset({ content: prompt.content });
    setDisplayedPromptId(prompt.id);
  }

  async function handleActivatePrompt(id: number) {
    setError(null);

    try {
      await activatePrompt(id);
      await handleSetPrompts();
    } catch (error) {
      setError(
        error instanceof Error ? error.message : "An unknown error occurred",
      );
      console.error(error);
    }
  }

  return (
    <form className="flex flex-col gap-6" onSubmit={handleSubmit(onSubmit)}>
      <p>
        <strong className="text-foreground-muted">Caution: </strong> The default
        prompt is designed to work with your resume, additional candidate
        information, and job search settings. Changing these scoring
        instructions may negatively affect scoring accuracy.
      </p>
      {error && <p className="text-error">{error}</p>}
      <InputWrapper
        label="Changes are not applied until you save, and editing an existing prompt saves the changes as a new version."
        htmlFor="promptText"
      >
        <textarea
          id="promptText"
          {...register("content")}
          className={`${inputStyle} min-h-64 w-full`}
        />
      </InputWrapper>
      <Button
        className="bg-primary enabled:hover:bg-secondary-foreground disabled:opacity-50 disabled:cursor-not-allowed rounded-md px-3 py-2"
        type="submit"
        disabled={!isDirty || isSubmitting}
      >
        Save New Version
      </Button>
      {prompts.length > 0 && (
        <div>
          <p>Prompt Versions: </p>
          {prompts.map((prompt) => (
            <div
              className="border-b border-border p-4 flex flex-col"
              key={prompt.id}
            >
              <div className="flex justify-between items-center">
                <span className="font-semibold text-foreground">
                  {prompt.is_default ? "Default" : "Custom"} Version{" "}
                  {prompt.version}
                </span>
                <div className="flex flex-wrap gap-2">
                  <Button
                    className={`bg-card rounded-md px-3 py-2 border border-border mt-auto cursor-pointer hover:bg-background-muted ${prompt.id === displayedPromptId ? "invisible" : ""}`}
                    type="button"
                    onClick={() => handleViewPrompt(prompt)}
                  >
                    View
                  </Button>
                  <Button
                    className={`bg-card rounded-md px-3 py-2 border border-border mt-auto cursor-pointer hover:bg-background-muted ${prompt.is_active ? "invisible" : ""}`}
                    type="button"
                    onClick={() => handleActivatePrompt(prompt.id)}
                  >
                    Activate
                  </Button>
                </div>
              </div>
              <span className="text-sm text-foreground-secondary">
                {new Date(prompt.created_at).toLocaleDateString()}
              </span>
            </div>
          ))}
        </div>
      )}
    </form>
  );
}
