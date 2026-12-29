from models.predictor import MODEL_PATH, META_PATH, load_model


def test_predictor_fails_closed_when_artifacts_are_not_packaged():
    if not MODEL_PATH.exists() or not META_PATH.exists():
        bundle, message = load_model()
        assert bundle is None
        assert "No trained model artifact" in message
