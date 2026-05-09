import AssignedIssueCard from "@/components/issues/AssignedIssueCard";
import PageWrapper from "@/components/motion/PageWrapper";
import StaggerItem from "@/components/motion/StaggerItem";
import StaggerList from "@/components/motion/StaggerList";
import { PageLoader } from "@/components/ui/page-loader";
import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination";
import { useMyIssues } from "@/hooks/useMyIssues";
import { useState } from "react";

const PAGE_SIZE = 10;

const IssuesPage = () => {
  const { data: issues, isLoading, isError } = useMyIssues();
  const [page, setPage] = useState(1);

  if (isLoading) {
    return (
      <PageLoader
        messages={["Fetching your issues...", "Looking across all projects...", "Almost there..."]}
      />
    );
  }

  const totalPages = Math.ceil(issues.length / PAGE_SIZE);
  const paginatedIssues = issues.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  // Build visible page numbers (show up to 5 pages around current)
  const getPageNumbers = () => {
    const pages: { key: string; value: number | "ellipsis" }[] = [];
    if (totalPages <= 7) {
      for (let i = 1; i <= totalPages; i++) pages.push({ key: `page-${i}`, value: i });
    } else {
      pages.push({ key: "page-1", value: 1 });
      if (page > 3) pages.push({ key: "ellipsis-start", value: "ellipsis" });
      for (let i = Math.max(2, page - 1); i <= Math.min(totalPages - 1, page + 1); i++) {
        pages.push({ key: `page-${i}`, value: i });
      }
      if (page < totalPages - 2) pages.push({ key: "ellipsis-end", value: "ellipsis" });
      pages.push({ key: `page-${totalPages}`, value: totalPages });
    }
    return pages;
  };

  return (
    <PageWrapper>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-semibold text-zinc-900 dark:text-zinc-100">My Issues</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
            Issues assigned to you across all projects.
          </p>
        </div>
        {issues.length > 0 && (
          <span className="text-sm text-muted-foreground">
            {issues.length} {issues.length === 1 ? "issue" : "issues"}
          </span>
        )}
      </div>

      {isError && <p className="text-sm text-destructive">Failed to load issues.</p>}

      {!isLoading && issues.length === 0 && (
        <div className="flex items-center justify-center min-h-[40vh]">
          <p className="text-sm text-muted-foreground">No issues assigned to you yet.</p>
        </div>
      )}

      {issues.length > 0 && (
        <div className="space-y-6">
          <StaggerList className="flex flex-col gap-3">
            {paginatedIssues.map((issue) => (
              <StaggerItem key={issue.id}>
                <AssignedIssueCard issue={issue} />
              </StaggerItem>
            ))}
          </StaggerList>

          {totalPages > 1 && (
            <Pagination>
              <PaginationContent>
                <PaginationItem>
                  <PaginationPrevious
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    aria-disabled={page === 1}
                    className={page === 1 ? "pointer-events-none opacity-50" : "cursor-pointer"}
                  />
                </PaginationItem>

                {getPageNumbers().map(({ key, value }) =>
                  value === "ellipsis" ? (
                    <PaginationItem key={key}>
                      <PaginationEllipsis />
                    </PaginationItem>
                  ) : (
                    <PaginationItem key={key}>
                      <PaginationLink
                        isActive={page === value}
                        onClick={() => setPage(value)}
                        className="cursor-pointer"
                      >
                        {value}
                      </PaginationLink>
                    </PaginationItem>
                  )
                )}

                <PaginationItem>
                  <PaginationNext
                    onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                    aria-disabled={page === totalPages}
                    className={
                      page === totalPages ? "pointer-events-none opacity-50" : "cursor-pointer"
                    }
                  />
                </PaginationItem>
              </PaginationContent>
            </Pagination>
          )}
        </div>
      )}
    </PageWrapper>
  );
};

export default IssuesPage;
