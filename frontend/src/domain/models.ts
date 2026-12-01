const MODEL_NAMES: Record<string, string> = {
  vit_b_16: 'ViT-B/16',
  efficientnet_b0: 'EfficientNet-B0',
  resnet50: 'ResNet50',
  densenet121: 'DenseNet121',
};

export const modelName = (architecture: string) => MODEL_NAMES[architecture] ?? architecture;
