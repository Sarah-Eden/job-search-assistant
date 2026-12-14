import { useForm } from "react-hook-form";
import InputWrapper, { inputStyle } from "../InputWrapper";
import { extractResume, addResume, activateResume, getResumes } from "@/api";
import { useEffect, useState } from "react";
import type { ResumeRecord } from "@/types";
import { Button } from "@base-ui/react";

type ResumeValues = { content: string; notes: string };

export default function ResumeForm() {
  const {
    register,
    handleSubmit,
    reset,
    setValue,
    formState: { isDirty, isSubmitting },
  } = useForm<ResumeValues>({
    defaultValues: { content: "", notes: "" },
  });
  const [resumes, setResumes] = useState<ResumeRecord[]>([]);
  const [displayedResumeId, setDisplayedResumeId] = useState<number | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);

  function confirmDiscardChanges(): boolean {
    return !isDirty || window.confirm("Discard unsaved changes?");
  }

  async function handleSetResumes() {
    try {
      const data = await getResumes();
      setResumes(data);
      const activeResume = data.find((resume) => resume.is_active);
      setDisplayedResumeId(activeResume?.id ?? null);
      reset({
        content: activeResume?.content ?? "",
        notes: activeResume?.notes ?? "",
      });
    } catch (error) {
      setError(
        error instanceof Error ? error.message : "An unknown error occurred",
      );
      console.error(error);
    }
  }

  useEffect(() => {
    handleSetResumes();
  }, []);

  async function onSubmit(data: ResumeValues) {
    setError(null);

    const content = data.content.trim();
    const notes = data.notes.trim() || null;
    if (!content) {
      setError("Resume content is required.");
      return;
    }

    try {
      await addResume(content, notes);
      await handleSetResumes();
    } catch (error) {
      setError(
        error instanceof Error ? error.message : "An unknown error occurred",
      );
      console.error(error);
    }
  }

  function handleViewResume(resume: ResumeRecord) {
    if (!confirmDiscardChanges()) return;
    reset({ content: resume.content, notes: resume?.notes ?? "" });
    setDisplayedResumeId(resume.id);
  }

  async function handleActivateResume(id: number) {
    setError(null);
    try {
      await activateResume(id);
      await handleSetResumes();
    } catch (error) {
      setError(
        error instanceof Error ? error.message : "An unknown error occurred",
      );
      console.error(error);
    }
  }

  function handleEnterNewResume() {
    if (!confirmDiscardChanges()) return;
    reset({ content: "", notes: "" });
    setDisplayedResumeId(null);
  }

  async function handleFileUpload(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    if (!confirmDiscardChanges()) return;
    setError(null);
    try {
      const resumeText = await extractResume(file);
      setValue("content", resumeText, { shouldDirty: true });
      setValue("notes", "", { shouldDirty: true });
      setDisplayedResumeId(null);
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
        <strong className="text-foreground-muted">Note:</strong> Resume details
        and additional information saved in this section are sent to the AI
        model as part of the job scoring process. Please consider removing
        personal information prior to saving.
      </p>
      <InputWrapper
        label="Upload your resume. (.pdf or .docx only)"
        htmlFor="uploadResume"
      >
        <input
          type="file"
          accept=".pdf, .docx"
          id="uploadResume"
          className={`${inputStyle} w-full min-w-0`}
          onChange={handleFileUpload}
        />
      </InputWrapper>
      <div className="flex flex-wrap justify-between items-center">
        {resumes.length > 0 ? (
          <Button
            className="bg-card rounded-md px-3 py-2 border border-border hover:bg-background-secondary cursor-pointer"
            type="button"
            onClick={() => handleEnterNewResume()}
          >
            Enter New Resume
          </Button>
        ) : (
          ""
        )}
      </div>
      {error && <p className="text-error">{error}</p>}
      <InputWrapper
        label={
          resumes.length > 0
            ? "Edit current resume. Changes are not applied until you save, and editing an existing version saves the changes as a new version. Upload a new document or select Enter New Resume to copy and paste a new resume."
            : "Upload a document or copy and paste your resume text into the box below."
        }
        htmlFor="resumeText"
      >
        <textarea
          id="resumeText"
          {...register("content")}
          placeholder={resumes.length === 0 ? "Enter resume text..." : ""}
          className={`${inputStyle} min-h-64 w-full`}
        />
      </InputWrapper>
      <InputWrapper
        label="Additional information the scorer should know? (optional)"
        htmlFor="extraNotes"
      >
        <textarea
          id="extraNotes"
          {...register("notes")}
          placeholder="1-2 sentences ex: a recent career change or qualifications or job preferences not included in your resume or search settings..."
          className={`${inputStyle} min-h-24 w-full`}
        />
      </InputWrapper>
      <Button
        className="bg-primary enabled:hover:bg-secondary-foreground disabled:opacity-50 disabled:cursor-not-allowed rounded-md px-3 py-2"
        type="submit"
        disabled={!isDirty || isSubmitting}
      >
        Save New Version
      </Button>
      {resumes.length > 0 && (
        <div>
          <p>Resume Versions:</p>
          {resumes.map((resume) => (
            <div
              className="border-b border-border p-4 flex flex-col hover:bg-background-secondary"
              key={resume.id}
            >
              <div className="flex justify-between items-center">
                <span className="font-semibold text-foreground">
                  Version {resume.version}
                </span>
                <div className="flex flex-wrap gap-2">
                  <Button
                    className={`bg-card rounded-md px-3 py-2 border border-border mt-auto cursor-pointer hover:bg-background-muted ${resume.id === displayedResumeId ? "invisible" : ""}`}
                    type="button"
                    onClick={() => handleViewResume(resume)}
                  >
                    View
                  </Button>
                  <Button
                    className={`bg-card rounded-md px-3 py-2 border border-border mt-auto cursor-pointer hover:bg-background-muted ${resume.is_active ? "invisible" : ""}`}
                    type="button"
                    onClick={() => handleActivateResume(resume.id)}
                  >
                    Activate
                  </Button>
                </div>
              </div>
              <span className="text-sm text-foreground-secondary">
                {new Date(resume.created_at).toLocaleDateString()}
              </span>
            </div>
          ))}
        </div>
      )}
    </form>
  );
}
