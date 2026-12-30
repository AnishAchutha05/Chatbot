"use client";

import * as React from "react";
import Link from "next/link";
import {
  BookOpenIcon,
  FileSearchIcon,
  FileTextIcon,
  InfoIcon,
  Loader2Icon,
  SearchIcon,
  SparklesIcon,
  XIcon,
} from "lucide-react";

import { EmptyPanel } from "@/components/common/empty-panel";
import { ErrorPanel } from "@/components/common/error-panel";
import { PageIntro } from "@/components/common/page-heading";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { useAsyncResource } from "@/hooks/use-async-resource";
import { errorMessage, formatDate } from "@/lib/format";
import { searchSyllabus, getSyllabusDocuments, getSubjects } from "@/services/api/academics";
import type {
  SyllabusDocument,
  SyllabusSearchResponse,
  SyllabusSearchResult,
  Subject,
} from "@/types/api";

type SyllabusData = {
  documents: SyllabusDocument[];
  subjects: Subject[];
};

const QUICK_QUERIES = [
  "What topics are covered in the syllabus?",
  "Explain the course outcomes",
  "What are the module contents?",
];

function SyllabusSkeleton() {
  return (
    <div className="space-y-5" aria-label="Loading syllabus">
      <div>
        <Skeleton className="h-4 w-24 bg-cream-deep/70" />
        <Skeleton className="mt-2 h-10 w-80 max-w-full bg-cream-deep/70" />
        <Skeleton className="mt-2 h-4 w-96 max-w-full bg-cream/80" />
      </div>
      <Skeleton className="h-64 rounded-2xl border-[1.5px] border-black/30 bg-white/80" />
      <div className="grid gap-4 md:grid-cols-2">
        {[0, 1, 2, 3].map((item) => (
          <Skeleton
            key={item}
            className="h-40 rounded-2xl border-[1.5px] border-black/30 bg-white/80"
          />
        ))}
      </div>
    </div>
  );
}

function DocumentCard({ document }: { document: SyllabusDocument }) {
  return (
    <article className="tactile-card flex h-full flex-col p-4">
      <div className="flex items-start justify-between gap-3">
        <span className="flex h-9 min-w-[4.4rem] items-center justify-center rounded-xl border-[1.5px] border-black bg-cream px-2 text-xs font-bold tracking-wide">
          {document.subject_code}
        </span>
        <div className="flex flex-wrap justify-end gap-1.5">
          {document.is_active && (
            <Badge variant="outline" className="border-sage/40 bg-sage-soft text-foreground">
              Active
            </Badge>
          )}
          <Badge variant="outline" className="border-black/25 bg-ivory">
            v{document.version}
          </Badge>
        </div>
      </div>

      <h3 className="mt-3 font-display text-xl leading-snug text-foreground">
        {document.subject_name}
      </h3>
      <p className="mt-1 text-xs text-muted-foreground">
        Academic year {document.academic_year_start}–{document.academic_year_end}
      </p>

      <dl className="mt-4 grid grid-cols-2 gap-x-3 gap-y-2 border-t border-black/10 pt-3 text-xs">
        <div>
          <dt className="font-semibold tracking-wide text-muted-foreground uppercase">Updated</dt>
          <dd className="mt-0.5 font-medium text-foreground">{formatDate(document.updated_at)}</dd>
        </div>
        <div>
          <dt className="font-semibold tracking-wide text-muted-foreground uppercase">Added</dt>
          <dd className="mt-0.5 font-medium text-foreground">{formatDate(document.created_at)}</dd>
        </div>
      </dl>

      <div className="mt-4 flex items-center justify-between gap-2 border-t border-black/10 pt-3">
        <span className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <FileTextIcon className="size-3.5" aria-hidden="true" />
          Document metadata only
        </span>
        <Link
          href={`/assistant?q=${encodeURIComponent(
            `Summarise the syllabus topics for ${document.subject_code} ${document.subject_name}.`,
          )}`}
          className="inline-flex items-center gap-1 text-xs font-semibold text-foreground underline-offset-4 hover:underline"
        >
          <SparklesIcon className="size-3.5" aria-hidden="true" />
          Ask about it
        </Link>
      </div>
    </article>
  );
}

function ResultCard({ result, index }: { result: SyllabusSearchResult; index: number }) {
  const scoreLabel =
    typeof result.score === "number" && Number.isFinite(result.score)
      ? `${Math.round(Math.max(0, Math.min(1, result.score)) * 100)}%`
      : null;

  return (
    <li className="rounded-2xl border-[1.5px] border-black bg-white p-4 shadow-[2px_2px_0_0_rgba(64,62,61,0.1)]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          <Badge variant="outline" className="border-black/25 bg-cream font-bold">
            {index + 1}. {result.subject_code}
          </Badge>
          <span className="truncate text-xs font-medium text-muted-foreground">
            {result.subject_name}
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          <Badge variant="outline" className="border-black/20 bg-ivory">
            v{result.version}
          </Badge>
          {scoreLabel && (
            <Badge variant="outline" className="border-black/25 bg-accent/60">
              Match {scoreLabel}
            </Badge>
          )}
        </div>
      </div>
      <p className="mt-3 text-sm leading-relaxed whitespace-pre-line text-foreground">
        {result.content}
      </p>
    </li>
  );
}

export function SyllabusPage() {
  const { data, loading, error, reload } = useAsyncResource<SyllabusData>(async () => {
    const [documents, subjects] = await Promise.all([getSyllabusDocuments(), getSubjects()]);
    return { documents, subjects };
  }, "syllabus");

  const [query, setQuery] = React.useState("");
  const [subjectCode, setSubjectCode] = React.useState<string>("all");
  const [searching, setSearching] = React.useState(false);
  const [searchError, setSearchError] = React.useState<string | null>(null);
  const [searchResult, setSearchResult] = React.useState<SyllabusSearchResponse | null>(null);
  const [searchAttempted, setSearchAttempted] = React.useState(false);
  const [selectedSubject, setSelectedSubject] = React.useState<string>("all");

  async function runSearch(rawQuery: string, code: string) {
    const trimmed = rawQuery.trim();
    if (!trimmed) {
      setSearchError("Enter a topic or keyword to search the syllabus.");
      return;
    }
    if (searching) return;

    setSearching(true);
    setSearchError(null);
    setSearchAttempted(true);
    try {
      const response = await searchSyllabus({
        query: trimmed,
        subject_code: code === "all" ? undefined : code,
        top_k: 5,
      });
      setSearchResult(response);
    } catch (err) {
      setSearchError(errorMessage(err));
      setSearchResult(null);
    } finally {
      setSearching(false);
    }
  }

  function handleSearch(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void runSearch(query, subjectCode);
  }

  if (loading) return <SyllabusSkeleton />;
  if (error || !data) {
    return (
      <ErrorPanel
        title="We couldn’t load your syllabus"
        error={error}
        onRetry={reload}
        className="mt-2"
      />
    );
  }

  const { documents, subjects } = data;
  const filteredDocuments =
    selectedSubject === "all"
      ? documents
      : documents.filter((document) => document.subject_code === selectedSubject);
  const subjectOptions = Array.from(
    new Map(
      [
        ...subjects.map((subject) => ({
          code: subject.subject_code,
          name: subject.subject_name,
        })),
        ...documents.map((document) => ({
          code: document.subject_code,
          name: document.subject_name,
        })),
      ].map((item) => [item.code, item]),
    ).values(),
  );
  const selectItems: Record<string, string> = {
    all: "All subjects",
    ...Object.fromEntries(subjectOptions.map((option) => [option.code, option.code])),
  };

  return (
    <div>
      <PageIntro
        eyebrow="Syllabus"
        title={
          <>
            Know what you’re <span className="highlight-word">studying.</span>
          </>
        }
        description="Browse your course syllabus documents and search indexed syllabus content by topic."
        action={
          <Link
            href="/assistant?q=What%20topics%20are%20covered%20in%20my%20syllabus%3F"
            className={buttonVariants({ variant: "outline", size: "sm" })}
          >
            <SparklesIcon className="size-4" aria-hidden="true" />
            Ask about syllabus
          </Link>
        }
      />

      <div className="space-y-5">
        {/* Semantic syllabus search */}
        <Card>
          <CardHeader className="flex-row items-start justify-between gap-3">
            <div>
              <CardTitle>Search syllabus topics</CardTitle>
              <CardDescription>
                Find indexed excerpts across your active syllabus documents.
              </CardDescription>
            </div>
            <span className="flex size-9 shrink-0 items-center justify-center rounded-xl border-[1.5px] border-black bg-accent">
              <FileSearchIcon className="size-4" aria-hidden="true" />
            </span>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleSearch} className="space-y-3">
              <div className="flex flex-col gap-2.5 lg:flex-row">
                <div className="relative flex-1">
                  <SearchIcon
                    className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
                    aria-hidden="true"
                  />
                  <label htmlFor="syllabus-search" className="sr-only">
                    Search syllabus topics
                  </label>
                  <Input
                    id="syllabus-search"
                    type="search"
                    value={query}
                    onChange={(event) => {
                      setQuery(event.target.value);
                      if (searchError) setSearchError(null);
                    }}
                    placeholder="e.g. data structures, normalization, thermodynamics…"
                    maxLength={500}
                    className="pl-9"
                    disabled={searching}
                  />
                </div>
                <div className="flex flex-col gap-2.5 sm:flex-row">
                  <Select
                    items={selectItems}
                    value={subjectCode}
                    onValueChange={(value) => {
                      if (typeof value === "string") setSubjectCode(value);
                    }}
                  >
                    <SelectTrigger
                      className="h-9! w-full min-w-[12rem] rounded-xl border-[1.5px] border-input bg-white px-3 text-sm shadow-[2px_2px_0_0_rgba(64,62,61,0.12)] sm:w-auto"
                      aria-label="Filter search by subject"
                      disabled={searching}
                    >
                      <SelectValue placeholder="All subjects" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All subjects</SelectItem>
                      {subjectOptions.map((option) => (
                        <SelectItem key={option.code} value={option.code}>
                          {option.code} · {option.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <Button type="submit" disabled={searching || !query.trim()} className="shrink-0">
                    {searching ? (
                      <>
                        <Loader2Icon className="size-4 animate-spin" aria-hidden="true" />
                        Searching…
                      </>
                    ) : (
                      <>
                        <SearchIcon className="size-4" aria-hidden="true" />
                        Search
                      </>
                    )}
                  </Button>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-[0.68rem] font-semibold tracking-wide text-muted-foreground uppercase">
                  Try:
                </span>
                {QUICK_QUERIES.map((suggestion) => (
                  <button
                    key={suggestion}
                    type="button"
                    onClick={() => {
                      setQuery(suggestion);
                      void runSearch(suggestion, subjectCode);
                    }}
                    disabled={searching}
                    className="rounded-full border border-black/20 bg-ivory px-2.5 py-1 text-xs font-medium text-foreground transition-colors hover:border-black hover:bg-cream disabled:opacity-50"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </form>

            {searchError && (
              <div
                role="alert"
                className="flex items-start gap-2 rounded-xl border-[1.5px] border-terracotta/35 bg-terracotta-soft/80 p-3 text-sm text-terracotta"
              >
                <InfoIcon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                <span>{searchError}</span>
              </div>
            )}

            {searchAttempted && !searching && !searchError && searchResult && (
              <div className="border-t border-black/10 pt-4">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-semibold text-foreground">
                    {searchResult.results.length > 0
                      ? `${searchResult.results.length} matching excerpt${
                          searchResult.results.length === 1 ? "" : "s"
                        }`
                      : "No matching excerpts"}
                  </p>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-muted-foreground">
                      “{searchResult.query}”
                      {searchResult.subject_code ? ` · ${searchResult.subject_code}` : ""}
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        setSearchResult(null);
                        setSearchAttempted(false);
                      }}
                      className="flex size-7 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-cream hover:text-foreground"
                      aria-label="Clear search results"
                    >
                      <XIcon className="size-3.5" aria-hidden="true" />
                    </button>
                  </div>
                </div>

                {searchResult.results.length === 0 ? (
                  <EmptyPanel
                    icon={FileSearchIcon}
                    title="No syllabus matches"
                    description="No indexed excerpts matched that query. Try broader keywords or a different subject."
                  />
                ) : (
                  <ul className="space-y-2.5">
                    {searchResult.results.map((result, index) => (
                      <ResultCard key={result.chunk_id} result={result} index={index} />
                    ))}
                  </ul>
                )}
              </div>
            )}

            {searching && (
              <div className="space-y-2.5 border-t border-black/10 pt-4" aria-label="Searching syllabus">
                {[0, 1].map((item) => (
                  <Skeleton key={item} className="h-24 rounded-2xl bg-cream/70" />
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Document metadata list */}
        <section>
          <div className="mb-3 flex flex-col gap-2.5 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h2 className="font-display text-2xl leading-tight text-foreground">
                Syllabus documents
              </h2>
              <p className="mt-0.5 text-sm text-muted-foreground">
                {filteredDocuments.length} document{filteredDocuments.length === 1 ? "" : "s"} for
                your current semester.
              </p>
            </div>
            {documents.length > 0 && (
              <Select
                items={selectItems}
                value={selectedSubject}
                onValueChange={(value) => {
                  if (typeof value === "string") setSelectedSubject(value);
                }}
              >
                <SelectTrigger
                  className="h-9! w-full min-w-[12.5rem] rounded-xl border-[1.5px] border-input bg-white px-3 text-sm shadow-[2px_2px_0_0_rgba(64,62,61,0.12)] sm:w-auto"
                  aria-label="Filter documents by subject"
                >
                  <SelectValue placeholder="All subjects" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All subjects</SelectItem>
                  {subjectOptions.map((option) => (
                    <SelectItem key={option.code} value={option.code}>
                      {option.code} · {option.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
          </div>

          {documents.length === 0 ? (
            <EmptyPanel
              icon={BookOpenIcon}
              title="No syllabus documents published"
              description="Syllabus documents for your enrolled subjects will appear here once your academic office publishes them."
              action={
                <Link
                  href="/assistant"
                  className={buttonVariants({ variant: "outline", size: "sm" })}
                >
                  <SparklesIcon className="size-4" aria-hidden="true" />
                  Ask the Assistant
                </Link>
              }
            />
          ) : filteredDocuments.length === 0 ? (
            <EmptyPanel
              icon={BookOpenIcon}
              title="No document for that subject"
              description="Choose a different subject filter or clear the filter to see all syllabus documents."
              action={
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setSelectedSubject("all")}
                >
                  Show all subjects
                </Button>
              }
            />
          ) : (
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {filteredDocuments.map((document) => (
                <DocumentCard key={document.id} document={document} />
              ))}
            </div>
          )}
        </section>

        {/* Backend capability note */}
        <div className="flex items-start gap-3 rounded-2xl border border-black/15 bg-ivory/75 p-4">
          <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg border border-black/20 bg-white">
            <InfoIcon className="size-4" aria-hidden="true" />
          </span>
          <div className="min-w-0">
            <p className="text-sm font-semibold text-foreground">About syllabus access</p>
            <p className="mt-1 text-sm leading-relaxed text-muted-foreground">
              Your syllabus library lists document metadata and supports topic search across
              indexed excerpts. Full-document downloads and module-by-module browsing aren’t
              available from the portal yet — ask the AI Assistant for a summary of any subject.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
