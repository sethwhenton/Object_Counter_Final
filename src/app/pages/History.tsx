import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Badge } from "../components/ui/badge";
import { authService } from "../services/auth";
import { deleteHistoryItem, getHistory, HistoryItem } from "../services/ai";
import { Search, Image as ImageIcon, Filter, Calendar, Trash2 } from "lucide-react";
import { formatDistanceToNow } from "date-fns";
import { cn } from "../components/ui/utils";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "../components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../components/ui/select";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../components/ui/alert-dialog";
import { toast } from "sonner";

const API_BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

function imageUrl(imagePath: string): string {
  // backend stores absolute path — we just need the filename
  const filename = imagePath.split(/[/\\]/).pop() ?? "";
  return `${API_BASE}/uploads/${filename}`;
}

export function History() {
  const username = authService.getCurrentUsername();

  const [allHistory, setAllHistory] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [filterMode, setFilterMode] = useState<string>("all");
  const [selectedItem, setSelectedItem] = useState<HistoryItem | null>(null);
  const [deleteItem, setDeleteItem] = useState<HistoryItem | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  useEffect(() => {
    if (!username) return;
    setLoading(true);
    getHistory(username)
      .then(setAllHistory)
      .catch((e) => console.error("[History] failed to load history", e))
      .finally(() => setLoading(false));
  }, [username]);

  const filteredHistory = allHistory.filter((item) => {
    const matchesSearch = item.objectType.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesMode = filterMode === "all" || item.mode === filterMode;
    return matchesSearch && matchesMode;
  });

  const objectTypes = Array.from(new Set(allHistory.map((item) => item.objectType)));

  const handleDeleteHistory = async () => {
    if (!username || !deleteItem) return;
    setIsDeleting(true);
    try {
      await deleteHistoryItem(username, deleteItem.id);
      setAllHistory((prev) => prev.filter((item) => item.id !== deleteItem.id));
      if (selectedItem?.id === deleteItem.id) {
        setSelectedItem(null);
      }
      toast.success("History item deleted");
      setDeleteItem(null);
    } catch (e) {
      console.error("[History] failed to delete history item", e);
      toast.error("Failed to delete history item");
    } finally {
      setIsDeleting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="w-8 h-8 border-4 border-blue-900 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <>
      <div className="p-8 max-w-7xl mx-auto space-y-8">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-3xl font-bold">Processing History</h1>
            <p className="text-muted-foreground mt-1">
              View and manage your object counting history
            </p>
          </div>
          <div className="text-right">
            <p className="text-3xl font-bold">{allHistory.length}</p>
            <p className="text-sm text-muted-foreground">Total Images</p>
          </div>
        </div>

        {/* Quick Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">Zero-shot</p>
                  <p className="text-2xl font-bold mt-1">
                    {allHistory.filter((h) => h.mode === "zero-shot").length}
                  </p>
                </div>
                <div className="p-3 bg-blue-900 text-white rounded-lg">
                  <ImageIcon className="w-6 h-6" />
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">Few-shot</p>
                  <p className="text-2xl font-bold mt-1">
                    {allHistory.filter((h) => h.mode === "few-shot").length}
                  </p>
                </div>
                <div className="p-3 bg-blue-900 text-white rounded-lg">
                  <ImageIcon className="w-6 h-6" />
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">Object Types</p>
                  <p className="text-2xl font-bold mt-1">{objectTypes.length}</p>
                </div>
                <div className="p-3 bg-blue-900 text-white rounded-lg">
                  <Filter className="w-6 h-6" />
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Filters */}
        <Card>
          <CardContent className="p-6">
            <div className="flex gap-4">
              <div className="flex-1 relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                <Input
                  placeholder="Search by object type..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-10"
                />
              </div>
              <Select value={filterMode} onValueChange={setFilterMode}>
                <SelectTrigger className="w-[200px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Modes</SelectItem>
                  <SelectItem value="zero-shot">Zero-shot</SelectItem>
                  <SelectItem value="few-shot">Few-shot</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* History List */}
        <Card>
          <CardHeader>
            <CardTitle>
              {filteredHistory.length} Result{filteredHistory.length !== 1 ? "s" : ""}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {filteredHistory.length === 0 ? (
              <div className="text-center py-16 text-muted-foreground">
                <ImageIcon className="w-16 h-16 mx-auto mb-4 opacity-50" />
                <p className="text-lg font-medium">
                  {searchQuery || filterMode !== "all" ? "No results found" : "No history yet"}
                </p>
                <p className="text-sm mt-1">
                  {searchQuery || filterMode !== "all"
                    ? "Try adjusting your filters"
                    : "Start counting objects to see your history"}
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                {filteredHistory.map((item) => (
                  <div
                    key={item.id}
                    onClick={() => setSelectedItem(item)}
                    className="flex items-center gap-4 p-4 rounded-lg border hover:bg-gray-50 cursor-pointer transition-all"
                  >
                    {/* Thumbnail */}
                    <div className="w-20 h-20 rounded-lg overflow-hidden bg-gray-100 flex-shrink-0">
                      <img
                        src={imageUrl(item.imagePath)}
                        alt={item.objectType}
                        className="w-full h-full object-cover"
                        onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }}
                      />
                    </div>
                    {/* Details */}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <h3 className="font-semibold truncate">{item.objectType}</h3>
                        <Badge
                          variant={item.mode === "zero-shot" ? "default" : "secondary"}
                          className={cn(
                            "text-xs",
                            item.mode === "zero-shot"
                              ? "bg-blue-900 text-white hover:bg-blue-800"
                              : "bg-gray-200 text-gray-700 hover:bg-gray-300"
                          )}
                        >
                          {item.mode}
                        </Badge>
                      </div>
                      <p className="text-sm text-muted-foreground">
                        Count: {item.correctedCount ?? item.predictedCount}
                        {item.correctedCount && (
                          <span className="text-blue-900 ml-1">(corrected from {item.predictedCount})</span>
                        )}
                        {" • "}
                        Confidence: {item.confidence}%
                      </p>
                    </div>
                    {/* Timestamp */}
                    <div className="text-right text-sm text-muted-foreground flex-shrink-0">
                      <div className="flex items-center gap-1">
                        <Calendar className="w-3 h-3" />
                        {formatDistanceToNow(new Date(item.timestamp), { addSuffix: true })}
                      </div>
                    </div>
                    <button
                      onClick={(event) => {
                        event.stopPropagation();
                        setDeleteItem(item);
                      }}
                      className="p-2 rounded-md text-red-600 hover:bg-red-50 hover:text-red-700 transition-colors"
                      aria-label="Delete history item"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Detail Modal */}
      <Dialog open={!!selectedItem} onOpenChange={() => setSelectedItem(null)}>
        <DialogContent className="max-w-3xl">
          <DialogHeader>
            <DialogTitle>Detection Details</DialogTitle>
          </DialogHeader>
          {selectedItem && (
            <div className="space-y-6">
              <div className="rounded-lg overflow-hidden">
                <img
                  src={imageUrl(selectedItem.imagePath)}
                  alt={selectedItem.objectType}
                  className="w-full"
                  onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }}
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">Object Type</p>
                  <p className="font-semibold text-lg">{selectedItem.objectType}</p>
                </div>
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">Detection Mode</p>
                  <Badge
                    className={cn(
                      selectedItem.mode === "zero-shot"
                        ? "bg-blue-900 text-white"
                        : "bg-gray-200 text-gray-700"
                    )}
                  >
                    {selectedItem.mode}
                  </Badge>
                </div>
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">Predicted Count</p>
                  <p className="font-semibold text-lg">{selectedItem.predictedCount}</p>
                </div>
                {selectedItem.correctedCount !== undefined && (
                  <div className="space-y-1">
                    <p className="text-sm text-muted-foreground">Corrected Count</p>
                    <p className="font-semibold text-lg text-blue-900">{selectedItem.correctedCount}</p>
                  </div>
                )}
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">Confidence</p>
                  <p className="font-semibold text-lg">{selectedItem.confidence}%</p>
                </div>
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">Processed</p>
                  <p className="font-semibold">
                    {formatDistanceToNow(new Date(selectedItem.timestamp), { addSuffix: true })}
                  </p>
                </div>
              </div>
              <div className="flex justify-end">
                <button
                  onClick={() => setDeleteItem(selectedItem)}
                  className="inline-flex items-center gap-2 px-3 py-2 rounded-md text-sm text-red-600 hover:bg-red-50 hover:text-red-700"
                >
                  <Trash2 className="w-4 h-4" />
                  Delete history item
                </button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      <AlertDialog open={!!deleteItem} onOpenChange={() => !isDeleting && setDeleteItem(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete history item?</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently remove this record from your account history.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={isDeleting}>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDeleteHistory}
              disabled={isDeleting}
              className="bg-red-600 hover:bg-red-700"
            >
              {isDeleting ? "Deleting..." : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}