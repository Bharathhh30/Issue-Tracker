import AssignedIssueCard from "@/components/issues/AssignedIssueCard";
import PageWrapper from "@/components/motion/PageWrapper";
import StaggerItem from "@/components/motion/StaggerItem";
import StaggerList from "@/components/motion/StaggerList";
import { PageLoader } from "@/components/ui/page-loader";
import { useMyIssues } from "@/hooks/useMyIssues";

const IssuesPage = () => {
  const { data: issues, isLoading, isError } = useMyIssues();

  if (isLoading) {
    return (
      <PageLoader
        messages={["Fetching your issues...", "Looking across all projects...", "Almost there..."]}
      />
    );
  }

  return (
    <PageWrapper>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-semibold text-zinc-900 dark:text-zinc-100">My Issues</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
            Issues assigned to you across all projects.
          </p>
        </div>
      </div>

      {isError && <p className="text-sm text-destructive">Failed to load issues.</p>}

      {!isLoading && issues.length === 0 && (
        <div className="flex items-center justify-center min-h-[40vh]">
          <p className="text-sm text-muted-foreground">No issues assigned to you yet.</p>
        </div>
      )}

      {issues.length > 0 && (
        <StaggerList className="flex flex-col gap-3">
          {issues.map((issue) => (
            <StaggerItem key={issue.id}>
              <AssignedIssueCard issue={issue} />
            </StaggerItem>
          ))}
        </StaggerList>
      )}
    </PageWrapper>
  );
};

export default IssuesPage;
