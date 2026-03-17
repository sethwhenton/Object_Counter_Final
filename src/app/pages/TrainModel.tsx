import { useState, useRef, useEffect } from "react";
import { useNavigate } from "react-router";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Progress } from "../components/ui/progress";
import { authService } from "../services/auth";
import { trainModel, getUserModels, deleteModel, TrainedModel } from "../services/ai";
import { Upload, Zap, X, CheckCircle2, Trash2, Image as ImageIcon } from "lucide-react";
import { toast } from "sonner";
import { formatDistanceToNow } from "date-fns";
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

export function TrainModel() {
  const navigate = useNavigate();
  const username = authService.getCurrentUsername();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [modelName, setModelName] = useState("");
  // store both the File object and a local preview URL
  const [trainingFiles, setTrainingFiles] = useState<{ file: File; previewUrl: string }[]>([]);
  const [isTraining, setIsTraining] = useState(false);
  const [trainingProgress, setTrainingProgress] = useState(0);
  const [trainedModel, setTrainedModel] = useState<TrainedModel | null>(null);
  const [models, setModels] = useState<TrainedModel[]>([]);
  const [deleteModelId, setDeleteModelId] = useState<string | null>(null);
  const [loadingModels, setLoadingModels] = useState(true);

  // Load existing models from backend on mount
  useEffect(() => {
    if (!username) return;
    setLoadingModels(true);
    getUserModels(username)
      .then(setModels)
      .catch((e) => console.error("[TrainModel] failed to fetch models", e))
      .finally(() => setLoadingModels(false));
  }, [username]);

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    const entries = files.map((f) => ({ file: f, previewUrl: URL.createObjectURL(f) }));
    setTrainingFiles((prev) => [...prev, ...entries]);
  };

  const removeImage = (index: number) => {
    setTrainingFiles((prev) => {
      URL.revokeObjectURL(prev[index].previewUrl);
      return prev.filter((_, i) => i !== index);
    });
  };

  const handleTrainModel = async () => {
    if (!modelName.trim()) { toast.error("Please enter a model name"); return; }
    if (trainingFiles.length < 3) { toast.error("Please upload at least 3 training images"); return; }
    if (!username) return;

    setIsTraining(true);
    setTrainingProgress(0);

    // Animate progress bar up to 85% while waiting
    const progressInterval = setInterval(() => {
      setTrainingProgress((prev) => prev >= 85 ? prev : prev + 5);
    }, 300);

    try {
      console.log(`[TrainModel] sending ${trainingFiles.length} images to backend...`);
      const model = await trainModel(modelName.trim(), username, trainingFiles.map((e) => e.file));

      clearInterval(progressInterval);
      setTrainingProgress(100);
      setTrainedModel(model);

      // Refresh model list
      const updated = await getUserModels(username);
      setModels(updated);

      toast.success("Model trained successfully!");
    } catch (error: any) {
      clearInterval(progressInterval);
      const msg = error?.response?.data?.detail ?? "Failed to train model";
      console.error("[TrainModel] training failed:", msg);
      toast.error(msg);
    } finally {
      setIsTraining(false);
    }
  };

  const handleReset = () => {
    trainingFiles.forEach((e) => URL.revokeObjectURL(e.previewUrl));
    setModelName("");
    setTrainingFiles([]);
    setTrainedModel(null);
    setTrainingProgress(0);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleDeleteModel = async (modelId: string) => {
    try {
      console.log(`[TrainModel] deleting model ${modelId}...`);
      await deleteModel(modelId);
      setModels((prev) => prev.filter((m) => m.id !== modelId));
      toast.success("Model deleted");
    } catch (e) {
      console.error("[TrainModel] delete failed", e);
      toast.error("Failed to delete model");
    } finally {
      setDeleteModelId(null);
    }
  };

  return (
    <>
      <div className="p-8 max-w-6xl mx-auto space-y-8">
        <div>
          <h1 className="text-3xl font-bold">Train Custom Model</h1>
          <p className="text-muted-foreground mt-1">
            Upload example images to create a specialized object detector
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Training Form */}
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Model Details</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label>Object Name</Label>
                  <Input
                    placeholder="e.g., Custom Widget, My Product"
                    value={modelName}
                    onChange={(e) => setModelName(e.target.value)}
                    disabled={isTraining}
                  />
                </div>

                <div className="space-y-2">
                  <Label>Training Images (min. 3)</Label>
                  <div
                    onClick={() => !isTraining && fileInputRef.current?.click()}
                    className="border-2 border-dashed rounded-lg p-6 cursor-pointer hover:border-blue-900 hover:bg-blue-50 transition-all text-center"
                  >
                    <Upload className="w-8 h-8 mx-auto mb-2 text-muted-foreground" />
                    <p className="text-sm font-medium">Click to upload images</p>
                    <p className="text-xs text-muted-foreground mt-1">
                      Upload multiple examples of the object
                    </p>
                  </div>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    multiple
                    onChange={handleFileUpload}
                    className="hidden"
                    disabled={isTraining}
                  />
                </div>

                {trainingFiles.length > 0 && (
                  <div>
                    <p className="text-sm font-medium mb-3">
                      {trainingFiles.length} image{trainingFiles.length !== 1 ? "s" : ""} uploaded
                    </p>
                    <div className="grid grid-cols-3 gap-2">
                      {trainingFiles.map(({ previewUrl }, index) => (
                        <div key={index} className="relative group">
                          <img
                            src={previewUrl}
                            alt={`Training ${index + 1}`}
                            className="w-full h-24 object-cover rounded-lg"
                          />
                          {!isTraining && (
                            <button
                              onClick={() => removeImage(index)}
                              className="absolute top-1 right-1 p-1 bg-red-500 text-white rounded-full opacity-0 group-hover:opacity-100 transition-opacity"
                            >
                              <X className="w-3 h-3" />
                            </button>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <Button
                  onClick={handleTrainModel}
                  disabled={isTraining || !modelName.trim() || trainingFiles.length < 3}
                  size="lg"
                  className="w-full bg-blue-900 hover:bg-blue-800"
                >
                  {isTraining ? "Training..." : "Train Model"}
                </Button>
              </CardContent>
            </Card>

            {/* Training Progress */}
            {isTraining && (
              <Card>
                <CardContent className="p-6 space-y-4">
                  <div className="text-center">
                    <div className="w-16 h-16 mx-auto bg-blue-900 rounded-full flex items-center justify-center mb-4">
                      <div className="w-8 h-8 border-4 border-white border-t-transparent rounded-full animate-spin" />
                    </div>
                    <h3 className="font-semibold text-lg">Training your model...</h3>
                    <p className="text-sm text-muted-foreground mt-1">
                      Extracting embeddings from {trainingFiles.length} images
                    </p>
                  </div>
                  <Progress value={trainingProgress} className="h-2" />
                  <p className="text-center text-sm text-muted-foreground">
                    {trainingProgress}% complete
                  </p>
                </CardContent>
              </Card>
            )}

            {/* Success */}
            {trainedModel && !isTraining && (
              <Card className="border-blue-900 bg-blue-50">
                <CardContent className="p-6 text-center space-y-4">
                  <div className="w-16 h-16 mx-auto bg-blue-900 rounded-full flex items-center justify-center">
                    <CheckCircle2 className="w-8 h-8 text-white" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-lg">Model Ready!</h3>
                    <p className="text-sm text-muted-foreground mt-1">
                      "{trainedModel.name}" trained on {trainedModel.trainingImageCount} images
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <Button onClick={() => navigate("/app/count")} className="flex-1 bg-blue-900 hover:bg-blue-800">
                      Use Now
                    </Button>
                    <Button onClick={handleReset} variant="outline" className="flex-1">
                      Train Another
                    </Button>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>

          {/* Trained Models List */}
          <div>
            <Card>
              <CardHeader>
                <CardTitle>Your Trained Models</CardTitle>
              </CardHeader>
              <CardContent>
                {loadingModels ? (
                  <div className="flex justify-center py-8">
                    <div className="w-6 h-6 border-2 border-blue-900 border-t-transparent rounded-full animate-spin" />
                  </div>
                ) : models.length === 0 ? (
                  <div className="text-center py-12 text-muted-foreground">
                    <ImageIcon className="w-12 h-12 mx-auto mb-3 opacity-50" />
                    <p>No models trained yet</p>
                    <p className="text-sm mt-1">Train your first model to get started</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {models.map((model) => (
                      <Card key={model.id}>
                        <CardContent className="p-4">
                          <div className="flex items-start gap-3">
                            <div className="p-2 bg-blue-900 text-white rounded-lg">
                              <Zap className="w-5 h-5" />
                            </div>
                            <div className="flex-1 min-w-0">
                              <h3 className="font-semibold truncate">{model.name}</h3>
                              <p className="text-sm text-muted-foreground">
                                {model.trainingImageCount} training images
                              </p>
                              <p className="text-xs text-muted-foreground mt-1">
                                Created {formatDistanceToNow(new Date(model.createdAt), { addSuffix: true })}
                              </p>
                            </div>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => setDeleteModelId(model.id)}
                              className="text-red-600 hover:text-red-700 hover:bg-red-50"
                            >
                              <Trash2 className="w-4 h-4" />
                            </Button>
                          </div>
                        </CardContent>
                      </Card>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>

      {/* Delete Confirmation */}
      <AlertDialog open={!!deleteModelId} onOpenChange={() => setDeleteModelId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Model?</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the trained model.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => deleteModelId && handleDeleteModel(deleteModelId)}
              className="bg-red-600 hover:bg-red-700"
            >
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}