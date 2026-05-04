import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { useAddProjectMember } from "@/hooks/useAddProjectMember";
import { useCreateProjectRole } from "@/hooks/useCreateProjectRole";
import { useProjectMembers } from "@/hooks/useProjectMembers";
import { useProjectRoles } from "@/hooks/useProjectRoles";
import { useUsers } from "@/hooks/useUsers";
import type { UserListItem } from "@/types/auth";
import type { ProjectRole } from "@/types/project";
import { Loader2, Plus, Search, UserPlus, Users } from "lucide-react";
import { useMemo, useState } from "react";
import { toast } from "sonner";

interface MembersTabProps {
  projectId: string;
}

export default function MembersTab({ projectId }: MembersTabProps) {
  const { data: members = [], isLoading: membersLoading } = useProjectMembers(projectId);
  const { data: users = [], isLoading: usersLoading } = useUsers();
  const { data: roles = [] } = useProjectRoles(projectId);
  const addMember = useAddProjectMember(projectId);
  const createRole = useCreateProjectRole(projectId);

  const [open, setOpen] = useState(false);
  const [roleOpen, setRoleOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [roleSearch, setRoleSearch] = useState("");
  const [selectedUser, setSelectedUser] = useState<UserListItem | null>(null);
  const [selectedRole, setSelectedRole] = useState<ProjectRole | null>(null);
  const [showCreateRole, setShowCreateRole] = useState(false);
  const [newRoleCode, setNewRoleCode] = useState("");
  const [newRoleLabel, setNewRoleLabel] = useState("");

  const memberUserIds = useMemo(() => new Set(members.map((m) => m.user_id)), [members]);

  const filteredUsers = useMemo(() => {
    return users.filter((u) => {
      if (memberUserIds.has(u.id)) return false;
      if (!search) return true;
      const q = search.toLowerCase();
      return (
        u.username.toLowerCase().includes(q) || (u.display_name?.toLowerCase().includes(q) ?? false)
      );
    });
  }, [users, memberUserIds, search]);

  const filteredRoles = useMemo(() => {
    if (!roleSearch) return roles;
    const q = roleSearch.toLowerCase();
    return roles.filter(
      (r) => r.label.toLowerCase().includes(q) || r.code.toLowerCase().includes(q)
    );
  }, [roles, roleSearch]);

  const getUserDisplay = (userId: string) => {
    const user = users.find((u) => u.id === userId);
    if (!user) return `${userId.slice(0, 8)}…`;
    return user.display_name ?? user.username;
  };

  const handleSelectUser = (user: UserListItem) => {
    setSelectedUser(user);
    setSearch("");
    setOpen(false);
  };

  const handleSelectRole = (role: ProjectRole) => {
    setSelectedRole(role);
    setRoleSearch("");
    setRoleOpen(false);
  };

  const handleAddMember = () => {
    if (!selectedUser || !selectedRole) return;

    addMember.mutate(
      { userId: selectedUser.id, roleId: selectedRole.id },
      {
        onSuccess: () => {
          toast.success(`${selectedUser.display_name ?? selectedUser.username} added to project`);
          setSelectedUser(null);
          setSelectedRole(null);
        },
        onError: (err: unknown) => {
          const message = err instanceof Error ? err.message : "Failed to add member";
          toast.error(message);
        },
      }
    );
  };

  const handleCreateRole = () => {
    if (!newRoleCode || !newRoleLabel) return;

    createRole.mutate(
      { code: newRoleCode.toUpperCase(), label: newRoleLabel },
      {
        onSuccess: () => {
          toast.success(`Role "${newRoleLabel}" created`);
          setNewRoleCode("");
          setNewRoleLabel("");
          setShowCreateRole(false);
        },
        onError: (err: unknown) => {
          const message = err instanceof Error ? err.message : "Failed to create role";
          toast.error(message);
        },
      }
    );
  };

  if (membersLoading) {
    return (
      <div className="flex items-center justify-center py-16">
        <Loader2 className="size-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-foreground">Members</h2>
        <div className="flex items-center gap-3">
          <Popover
            open={showCreateRole}
            onOpenChange={(open) => {
              setShowCreateRole(open);
              if (!open) {
                setNewRoleCode("");
                setNewRoleLabel("");
              }
            }}
          >
            <PopoverTrigger asChild>
              <Button variant="outline" size="sm">
                <Plus className="size-4 mr-1.5" />
                Create Role
              </Button>
            </PopoverTrigger>
            <PopoverContent className="w-[280px] p-4 space-y-3" align="end">
              <p className="text-sm font-medium">New Role</p>
              <label className="space-y-1.5 block">
                <span className="text-xs font-medium text-muted-foreground uppercase tracking-wide">
                  Code
                </span>
                <input
                  className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
                  placeholder="e.g. TESTER"
                  value={newRoleCode}
                  onChange={(e) =>
                    setNewRoleCode(e.target.value.toUpperCase().replace(/[^A-Z_]/g, ""))
                  }
                />
              </label>
              <label className="space-y-1.5 block">
                <span className="text-xs font-medium text-muted-foreground uppercase tracking-wide">
                  Label
                </span>
                <input
                  className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
                  placeholder="e.g. Tester"
                  value={newRoleLabel}
                  onChange={(e) => setNewRoleLabel(e.target.value)}
                />
              </label>
              <Button
                onClick={handleCreateRole}
                disabled={!newRoleCode || !newRoleLabel || createRole.isPending}
                size="sm"
                className="w-full"
              >
                {createRole.isPending ? (
                  <Loader2 className="size-4 animate-spin mr-1.5" />
                ) : (
                  <Plus className="size-4 mr-1.5" />
                )}
                Create
              </Button>
            </PopoverContent>
          </Popover>
          <span className="text-sm text-muted-foreground">
            {members.length} member{members.length !== 1 ? "s" : ""}
          </span>
        </div>
      </div>

      {/* Add Member Section */}
      <div className="flex items-end gap-3 p-4 rounded-lg border bg-card">
        <div className="flex-1 space-y-1.5">
          <span className="text-xs font-medium text-muted-foreground uppercase tracking-wide">
            Add Member
          </span>
          <Popover open={open} onOpenChange={setOpen}>
            <PopoverTrigger asChild>
              <Button variant="outline" className="w-full justify-start font-normal">
                {selectedUser ? (
                  <span>{selectedUser.display_name ?? selectedUser.username}</span>
                ) : (
                  <span className="text-muted-foreground">Search users…</span>
                )}
              </Button>
            </PopoverTrigger>
            <PopoverContent className="w-[300px] p-0" align="start">
              <div className="flex items-center border-b px-3">
                <Search className="mr-2 size-4 shrink-0 opacity-50" />
                <input
                  className="flex h-10 w-full rounded-md bg-transparent py-3 text-sm outline-none placeholder:text-muted-foreground"
                  placeholder="Search by name or username…"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>
              <div className="max-h-[200px] overflow-y-auto p-1">
                {usersLoading ? (
                  <div className="flex items-center justify-center py-6">
                    <Loader2 className="size-4 animate-spin text-muted-foreground" />
                  </div>
                ) : filteredUsers.length === 0 ? (
                  <p className="py-6 text-center text-sm text-muted-foreground">No users found</p>
                ) : (
                  filteredUsers.map((user) => (
                    <button
                      type="button"
                      key={user.id}
                      className="relative flex w-full cursor-pointer select-none items-center rounded-sm px-2 py-1.5 text-sm outline-none hover:bg-accent hover:text-accent-foreground"
                      onClick={() => handleSelectUser(user)}
                    >
                      <div className="flex flex-col">
                        <span className="font-medium">{user.display_name ?? user.username}</span>
                        {user.display_name && (
                          <span className="text-xs text-muted-foreground">@{user.username}</span>
                        )}
                      </div>
                    </button>
                  ))
                )}
              </div>
            </PopoverContent>
          </Popover>
        </div>

        <div className="w-[200px] space-y-1.5">
          <span className="text-xs font-medium text-muted-foreground uppercase tracking-wide">
            Role
          </span>
          <Popover open={roleOpen} onOpenChange={setRoleOpen}>
            <PopoverTrigger asChild>
              <Button variant="outline" className="w-full justify-start font-normal">
                {selectedRole ? (
                  <span>{selectedRole.label}</span>
                ) : (
                  <span className="text-muted-foreground">Search roles…</span>
                )}
              </Button>
            </PopoverTrigger>
            <PopoverContent className="w-[200px] p-0" align="start">
              <div className="flex items-center border-b px-3">
                <Search className="mr-2 size-4 shrink-0 opacity-50" />
                <input
                  className="flex h-10 w-full rounded-md bg-transparent py-3 text-sm outline-none placeholder:text-muted-foreground"
                  placeholder="Search roles…"
                  value={roleSearch}
                  onChange={(e) => setRoleSearch(e.target.value)}
                />
              </div>
              <div className="max-h-[200px] overflow-y-auto p-1">
                {filteredRoles.length === 0 ? (
                  <p className="py-6 text-center text-sm text-muted-foreground">No roles found</p>
                ) : (
                  filteredRoles.map((role) => (
                    <button
                      type="button"
                      key={role.id}
                      className="relative flex w-full cursor-pointer select-none items-center rounded-sm px-2 py-1.5 text-sm outline-none hover:bg-accent hover:text-accent-foreground"
                      onClick={() => handleSelectRole(role)}
                    >
                      <div className="flex flex-col">
                        <span className="font-medium">{role.label}</span>
                        <span className="text-xs text-muted-foreground">{role.code}</span>
                      </div>
                    </button>
                  ))
                )}
              </div>
            </PopoverContent>
          </Popover>
        </div>

        <Button
          onClick={handleAddMember}
          disabled={!selectedUser || !selectedRole || addMember.isPending}
          size="sm"
          className="shrink-0"
        >
          {addMember.isPending ? (
            <Loader2 className="size-4 animate-spin" />
          ) : (
            <UserPlus className="size-4" />
          )}
          <span className="ml-1.5">Add</span>
        </Button>
      </div>

      {/* Members List */}
      {members.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 text-center space-y-4">
          <Users className="size-12 text-muted-foreground" />
          <div className="space-y-2">
            <h3 className="text-base font-semibold text-foreground">No members yet</h3>
            <p className="text-sm text-muted-foreground max-w-md">
              Add team members to collaborate on this project.
            </p>
          </div>
        </div>
      ) : (
        <div className="divide-y rounded-lg border bg-card">
          {members.map((member) => (
            <div key={member.id} className="flex items-center justify-between p-3">
              <div className="flex items-center gap-3">
                <div className="flex size-8 items-center justify-center rounded-full bg-muted text-xs font-medium">
                  {getUserDisplay(member.user_id).charAt(0).toUpperCase()}
                </div>
                <span className="text-sm font-medium">{getUserDisplay(member.user_id)}</span>
              </div>
              <Badge variant="secondary" className="text-xs">
                {member.role.label}
              </Badge>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
