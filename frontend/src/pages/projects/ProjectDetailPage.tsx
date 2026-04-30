import PageWrapper from "@/components/motion/PageWrapper";
import { Folder } from "lucide-react";
import { useParams } from "react-router-dom";

interface ProjectDetailPageParams {
  projectId: string;
}

const ProjectDetailPage = () => {
  const { projectId } = useParams<ProjectDetailPageParams>();

  return (
    <PageWrapper>
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center space-y-6 bg-muted/30 rounded-lg border p-8 max-w-md">
          <div className="flex justify-center">
            <Folder className="size-12 text-muted-foreground" />
          </div>
          <div className="space-y-2">
            <h1 className="text-2xl font-semibold text-foreground">Project Detail</h1>
            <p className="text-sm text-muted-foreground">
              Project ID: <span className="font-mono">{projectId}</span>
            </p>
          </div>
        </div>
      </div>
    </PageWrapper>
  );
};

export default ProjectDetailPage;
