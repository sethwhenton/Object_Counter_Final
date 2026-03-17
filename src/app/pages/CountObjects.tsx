import { useState, useRef, useEffect } from "react";
import { useNavigate } from "react-router";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../components/ui/select";
import { Progress } from "../components/ui/progress";
import { authService } from "../services/auth";
import { countObjects, submitCorrection, retrainFromFeedback, getUserModels, CountResult, TrainedModel } from "../services/ai";
import { Upload, AlertTriangle, X, CheckCircle } from "lucide-react";
import { toast } from "sonner";
import { cn } from "../components/ui/utils";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../components/ui/alert-dialog";

type Mode = "zero-shot" | "few-shot";

export function CountObjects() {
  const navigate = useNavigate();
  const username = authService.getCurrentUsername();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [mode, setMode] = useState<Mode>("zero-shot");
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imageUrl, setImageUrl] = useState<string>("");
  const [objectType, setObjectType] = useState("");
  const [selectedModel, setSelectedModel] = useState<string>("");
  const [isProcessing, setIsProcessing] = useState(false);
  const [result, setResult] = useState<CountResult | null>(null);
  const [correctionValue, setCorrectionValue] = useState("");
  const [showRestricted, setShowRestricted] = useState(false);
  const [isRetraining, setIsRetraining] = useState(false);
  
  const [models, setModels] = useState<TrainedModel[]>([]);

  // Load models on mount so the dropdown works
  useEffect(() => {
    if (!username) return;
    getUserModels(username)
      .then(setModels)
      .catch((e) => console.error("[CountObjects] failed to load models", e));
  }, [username]);

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const url = URL.createObjectURL(file);
      setImageFile(file);
      setImageUrl(url);
      setResult(null);
      setCorrectionValue("");
    }
  };

  const handleAnalyze = async () => {
    if (!imageFile || !imageUrl) {
      toast.error("Please upload an image first");
      return;
    }

    if (mode === "zero-shot" && !objectType.trim()) {
      toast.error("Please enter what you want to count");
      return;
    }

    if (mode === "few-shot" && !selectedModel) {
      toast.error("Please select a trained model");
      return;
    }

    if (!username) return;

    setIsProcessing(true);
    setResult(null);

    try {
      const modelName = mode === "few-shot" 
        ? models.find(m => m.id === selectedModel)?.name || ""
        : objectType;

      const countResult = await countObjects(
        imageFile,
        imageUrl,
        modelName,
        mode,
        username,
        selectedModel
      );

      setResult(countResult);

      if (countResult.isRestricted) {
        setShowRestricted(true);
      } else {
        toast.success("Image analyzed successfully!");
      }
    } catch (error: any) {
      const msg = error?.response?.data?.detail ?? "Failed to analyze image";
      console.error("[CountObjects] analysis failed:", msg);
      toast.error(msg);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleSaveCorrection = async () => {
    if (!result || !username) return;

    const corrected = parseInt(correctionValue);
    if (isNaN(corrected) || corrected < 0) {
      toast.error("Please enter a valid number");
      return;
    }

    try {
      await submitCorrection(result.id, corrected);
      setResult({ ...result, correctedCount: corrected });
      toast.success("Correction saved!");
      setCorrectionValue("");
    } catch (e) {
      console.error("[CountObjects] correction failed", e);
      toast.error("Failed to save correction");
    }
  };

  const handleImproveFromCorrection = async () => {
    if (!result || !username || result.correctedCount === undefined) {
      toast.error("Save a correction before improving the model");
      return;
    }

    setIsRetraining(true);
    try {
      const retrainResult = await retrainFromFeedback(
        username,
        result.objectType,
        result.mode === "few-shot" ? result.modelId : undefined,
        result.objectType
      );

      const refreshedModels = await getUserModels(username);
      setModels(refreshedModels);

      toast.success(
        retrainResult.updatedExisting
          ? `Updated model "${retrainResult.name}" using your corrections`
          : `Created model "${retrainResult.name}" from your corrections`
      );
    } catch (e: any) {
      const msg = e?.response?.data?.detail ?? "Failed to improve model from correction";
      console.error("[CountObjects] feedback retrain failed", msg);
      toast.error(msg);
    } finally {
      setIsRetraining(false);
    }
  };

  const handleReset = () => {
    if (imageUrl) URL.revokeObjectURL(imageUrl);
    setImageFile(null);
    setImageUrl("");
    setObjectType("");
    setSelectedModel("");
    setResult(null);
    setCorrectionValue("");
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  return (
    <>
      <div className="h-full flex">
        {/* Left Panel - Inputs */}
        <div className="w-[400px] border-r bg-white p-6 space-y-6 overflow-auto">
          <div>
            <h2 className="text-2xl font-bold">Count Objects</h2>
            <p className="text-sm text-muted-foreground mt-1">
              Upload an image and let AI count objects
            </p>
          </div>

          {/* Image Upload */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Upload Image</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div
                onClick={() => fileInputRef.current?.click()}
                className={cn(
                  "border-2 border-dashed rounded-lg p-8 cursor-pointer transition-all hover:border-blue-900 hover:bg-blue-50",
                  imageUrl && "border-blue-900 bg-blue-50"
                )}
              >
                {imageUrl ? (
                  <div className="space-y-3">
                    <img
                      src={imageUrl}
                      alt="Preview"
                      className="w-full h-40 object-cover rounded-lg"
                    />
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleReset();
                      }}
                      className="w-full"
                    >
                      <X className="w-4 h-4 mr-2" />
                      Remove
                    </Button>
                  </div>
                ) : (
                  <div className="text-center">
                    <Upload className="w-10 h-10 mx-auto mb-3 text-muted-foreground" />
                    <p className="text-sm font-medium">Click to upload</p>
                    <p className="text-xs text-muted-foreground mt-1">
                      or drag and drop
                    </p>
                  </div>
                )}
              </div>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                onChange={handleFileUpload}
                className="hidden"
              />
            </CardContent>
          </Card>

          {/* Mode Selection */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Detection Mode</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <Button
                  variant={mode === "zero-shot" ? "default" : "outline"}
                  onClick={() => setMode("zero-shot")}
                  className={cn(
                    mode === "zero-shot" && "bg-blue-900 hover:bg-blue-800"
                  )}
                >
                  Zero-shot
                </Button>
                <Button
                  variant={mode === "few-shot" ? "default" : "outline"}
                  onClick={() => setMode("few-shot")}
                  className={cn(
                    mode === "few-shot" && "bg-blue-900 hover:bg-blue-800"
                  )}
                >
                  Few-shot
                </Button>
              </div>

              {mode === "zero-shot" ? (
                <div className="space-y-2">
                  <Label>What do you want to count?</Label>
                  <Input
                    placeholder="e.g., apples, cars, people"
                    value={objectType}
                    onChange={(e) => setObjectType(e.target.value)}
                  />
                </div>
              ) : (
                <div className="space-y-2">
                  <Label>Select trained model</Label>
                  {models.length === 0 ? (
                    <div className="text-center py-6 border-2 border-dashed rounded-lg">
                      <p className="text-sm text-muted-foreground mb-3">
                        No models trained yet
                      </p>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => navigate("/app/train")}
                      >
                        Train New Model
                      </Button>
                    </div>
                  ) : (
                    <Select value={selectedModel} onValueChange={setSelectedModel}>
                      <SelectTrigger>
                        <SelectValue placeholder="Choose a model" />
                      </SelectTrigger>
                      <SelectContent>
                        {models.map((model) => (
                          <SelectItem key={model.id} value={model.id}>
                            {model.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Analyze Button */}
          <Button
            onClick={handleAnalyze}
            disabled={isProcessing || !imageUrl}
            size="lg"
            className="w-full bg-blue-900 hover:bg-blue-800"
          >
            {isProcessing ? "Analyzing..." : "Analyze Image"}
          </Button>
        </div>

        {/* Right Panel - Results */}
        <div className="flex-1 bg-gray-50 p-8 overflow-auto">
          {isProcessing && (
            <div className="max-w-2xl mx-auto space-y-4">
              <Card>
                <CardContent className="p-8 text-center space-y-4">
                  <div className="w-16 h-16 mx-auto bg-blue-900 rounded-full flex items-center justify-center animate-pulse">
                    <div className="w-8 h-8 border-4 border-white border-t-transparent rounded-full animate-spin" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-lg">Analyzing image...</h3>
                    <p className="text-sm text-muted-foreground mt-1">
                      AI is processing your image
                    </p>
                  </div>
                  <Progress value={66} className="h-2" />
                </CardContent>
              </Card>
            </div>
          )}

          {!isProcessing && !result && (
            <div className="max-w-2xl mx-auto h-full flex items-center justify-center">
              <div className="text-center text-muted-foreground">
                <Upload className="w-16 h-16 mx-auto mb-4 opacity-50" />
                <p className="text-lg font-medium">Results will appear here</p>
                <p className="text-sm mt-1">Upload an image and click Analyze</p>
              </div>
            </div>
          )}

          {!isProcessing && result && !result.isRestricted && (
            <div className="max-w-2xl mx-auto space-y-6">
              {/* Image Display */}
              <Card>
                <CardContent className="p-6">
                  <img
                    src={result.imageUrl}
                    alt="Analyzed"
                    className="w-full rounded-lg"
                  />
                </CardContent>
              </Card>

              {/* Results */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <CheckCircle className="w-5 h-5 text-blue-900" />
                    Detection Results
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="grid grid-cols-3 gap-4">
                    <div>
                      <p className="text-sm text-muted-foreground">Object</p>
                      <p className="text-2xl font-bold mt-1">{result.objectType}</p>
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Count</p>
                      <p className="text-2xl font-bold mt-1 text-blue-900">
                        {result.correctedCount ?? result.predictedCount}
                      </p>
                      {result.correctedCount !== undefined && (
                        <p className="text-xs text-blue-900 mt-1">Corrected</p>
                      )}
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Confidence</p>
                      <p className="text-2xl font-bold mt-1">{result.confidence}%</p>
                    </div>
                  </div>

                  {result.segments.length > 0 && (
                    <div className="pt-4 border-t space-y-3">
                      <Label className="text-sm font-medium">Segmentation Previews</Label>
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                        {result.segments.map((segment) => (
                          <div key={`${segment.index}-${segment.imageUrl}`} className="space-y-1">
                            <img
                              src={segment.imageUrl}
                              alt={`Segment ${segment.index}`}
                              className="w-full h-20 object-cover rounded-md border"
                            />
                            <p className="text-xs text-muted-foreground">
                              Match: {(segment.similarity * 100).toFixed(0)}%
                            </p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Correction Input */}
                  <div className="pt-4 border-t">
                    <Label className="text-sm font-medium mb-3 block">
                      Correct the count (optional)
                    </Label>
                    <div className="flex gap-2">
                      <Input
                        type="number"
                        min="0"
                        placeholder="Enter correct count"
                        value={correctionValue}
                        onChange={(e) => setCorrectionValue(e.target.value)}
                      />
                      <Button 
                        onClick={handleSaveCorrection} 
                        disabled={!correctionValue}
                        className="bg-blue-900 hover:bg-blue-800"
                      >
                        Save
                      </Button>
                    </div>
                    <Button
                      onClick={handleImproveFromCorrection}
                      disabled={isRetraining || result.correctedCount === undefined}
                      variant="outline"
                      className="mt-3 w-full"
                    >
                      {isRetraining ? "Improving model..." : "Improve model with correction"}
                    </Button>
                  </div>
                </CardContent>
              </Card>
            </div>
          )}
        </div>
      </div>

      {/* Restricted Content Dialog */}
      <AlertDialog open={showRestricted} onOpenChange={setShowRestricted}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <div className="mx-auto w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mb-4">
              <AlertTriangle className="w-8 h-8 text-red-600" />
            </div>
            <AlertDialogTitle className="text-center text-xl">
              Restricted Content
            </AlertDialogTitle>
            <AlertDialogDescription className="text-center">
              This image contains objects that cannot be processed due to safety restrictions.
              Military-related content is not allowed on this platform.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter className="sm:justify-center">
            <AlertDialogAction
              onClick={() => {
                setShowRestricted(false);
                handleReset();
              }}
              className="bg-blue-900 hover:bg-blue-800"
            >
              Upload Another Image
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}