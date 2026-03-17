/**
 * ai.ts
 * AI operations service — all inference/training goes through the backend.
 *
 * Console logging:
 *   [ai] operation...  (start)
 *   [ai] ✓ result      (success - minimal)
 *   [ai] ✗ reason      (failure)
 */
import api from "./api";

const API_BASE_URL = (api.defaults.baseURL as string) ?? "http://localhost:8000";

export interface SegmentPreview {
  imageUrl: string;
  similarity: number;
  index: number;
}

export interface CountResult {
  id: string;
  username: string;
  objectType: string;
  predictedCount: number;
  correctedCount?: number;
  confidence: number;
  imageUrl: string;           // local blob URL for display (not stored in backend)
  mode: "zero-shot" | "few-shot";
  modelId?: string;
  segments: SegmentPreview[];
  timestamp: string;
  isRestricted?: boolean;
}

export interface TrainedModel {
  id: string;
  name: string;
  trainingImageCount: number;
  createdAt: string;
}

export interface RetrainFeedbackResult {
  modelId: string;
  name: string;
  trainingImageCount: number;
  updatedExisting: boolean;
  createdAt: string;
}

export interface HistoryItem {
  id: string;
  objectType: string;
  mode: string;
  predictedCount: number;
  correctedCount?: number;
  confidence: number;
  imagePath: string;
  timestamp: string;
}

// ── Count objects ────────────────────────────────────────────────────────────
export async function countObjects(
  imageFile: File,
  imageUrl: string,           // local blob URL for immediate display
  objectType: string,
  mode: "zero-shot" | "few-shot",
  username: string,
  modelId?: string
): Promise<CountResult> {
  console.log(`[ai] counting "${objectType}" in ${imageFile.name} (${mode})...`);

  const form = new FormData();
  form.append("image", imageFile);
  form.append("mode", mode);
  form.append("object_name", objectType);
  form.append("username", username);
  if (modelId) form.append("model_id", modelId);

  const { data } = await api.post("/count", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });

  const result: CountResult = {
    id: data.id,
    username: data.username,
    objectType: data.object_type,
    predictedCount: data.predicted_count,
    confidence: data.confidence,
    imageUrl,                 // keep local blob URL for rendering
    mode: data.mode,
    modelId,
    segments: Array.isArray(data.segments)
      ? data.segments.map((segment: any) => ({
          imageUrl: `${API_BASE_URL}${segment.image_url}`,
          similarity: Number(segment.similarity ?? 0),
          index: Number(segment.index ?? 0),
        }))
      : [],
    timestamp: data.timestamp,
    isRestricted: data.is_restricted ?? false,
  };

  if (result.isRestricted) {
    console.warn("[ai] ✗ request blocked — restricted content detected");
  } else {
    console.log(`[ai] ✓ count=${result.predictedCount}, confidence=${result.confidence.toFixed(1)}%`);
  }

  return result;
}

// ── Train a model ────────────────────────────────────────────────────────────
export async function trainModel(
  modelName: string,
  username: string,
  imageFiles: File[]
): Promise<TrainedModel> {
  console.log(`[ai] training model "${modelName}" with ${imageFiles.length} image(s)...`);

  const form = new FormData();
  form.append("model_name", modelName);
  form.append("username", username);
  imageFiles.forEach((f) => form.append("images", f));

  const { data } = await api.post("/train", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });

  const model: TrainedModel = {
    id: data.model_id,
    name: data.name,
    trainingImageCount: data.training_image_count,
    createdAt: data.created_at,
  };

  console.log(`[ai] ✓ model "${model.name}" trained (id: ${model.id})`);
  return model;
}

// ── Get user's trained models ─────────────────────────────────────────────────
export async function getUserModels(username: string): Promise<TrainedModel[]> {
  console.log(`[ai] fetching models for "${username}"...`);
  const { data } = await api.get(`/models/${username}`);
  const models: TrainedModel[] = data.map((m: any) => ({
    id: m.id,
    name: m.name,
    trainingImageCount: m.training_image_count,
    createdAt: m.created_at,
  }));
  console.log(`[ai] ✓ ${models.length} model(s) loaded`);
  return models;
}

// ── Delete a model ────────────────────────────────────────────────────────────
export async function deleteModel(modelId: string): Promise<void> {
  console.log(`[ai] deleting model ${modelId}...`);
  await api.delete(`/models/${modelId}`);
  console.log(`[ai] ✓ model deleted`);
}

// ── Get history ───────────────────────────────────────────────────────────────
export async function getHistory(username: string): Promise<HistoryItem[]> {
  console.log(`[ai] fetching history for "${username}"...`);
  const { data } = await api.get(`/history/${username}`);
  const items: HistoryItem[] = data.items.map((item: any) => ({
    id: item.id,
    objectType: item.object_type,
    mode: item.mode,
    predictedCount: item.predicted_count,
    correctedCount: item.corrected_count ?? undefined,
    confidence: item.confidence,
    imagePath: item.image_path,
    timestamp: item.timestamp,
  }));
  console.log(`[ai] ✓ ${items.length} history item(s) loaded`);
  return items;
}

// ── Delete history item ──────────────────────────────────────────────────────
export async function deleteHistoryItem(username: string, recordId: string): Promise<void> {
  console.log(`[ai] deleting history record ${recordId} for "${username}"...`);
  await api.delete(`/history/${username}/${recordId}`);
  console.log("[ai] ✓ history record deleted");
}

// ── Submit correction ─────────────────────────────────────────────────────────
export async function submitCorrection(
  recordId: string,
  correctedCount: number
): Promise<void> {
  console.log(`[ai] submitting correction: record=${recordId}, count=${correctedCount}...`);
  await api.post("/correct", { record_id: recordId, corrected_count: correctedCount });
  console.log("[ai] ✓ correction saved");
}

// ── Retrain from corrected feedback ─────────────────────────────────────────
export async function retrainFromFeedback(
  username: string,
  objectType: string,
  modelId?: string,
  modelName?: string
): Promise<RetrainFeedbackResult> {
  console.log(`[ai] retraining from feedback for "${objectType}"...`);
  const { data } = await api.post("/train/retrain-from-feedback", {
    username,
    object_type: objectType,
    model_id: modelId,
    model_name: modelName,
  });

  const result: RetrainFeedbackResult = {
    modelId: data.model_id,
    name: data.name,
    trainingImageCount: data.training_image_count,
    updatedExisting: data.updated_existing,
    createdAt: data.created_at,
  };

  console.log(`[ai] ✓ feedback retrain complete (model=${result.name})`);
  return result;
}
