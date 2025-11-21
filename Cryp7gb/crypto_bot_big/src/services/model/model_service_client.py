"""
Model Service Client for Institutional Crypto Trading System

This module implements a client for the model service.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Union, Any
import aiohttp

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelServiceClient:
    """
    Client for the model service.
    Provides methods for interacting with the model service API.
    """

    def __init__(
        self,
        host: str = "localhost",
        port: int = 8506,
        timeout: int = 30
    ):
        """
        Initialize the model service client.

        Args:
            host: Host of the model service
            port: Port of the model service
            timeout: Request timeout in seconds
        """
        self.host = host
        self.port = port
        self.timeout = timeout
        self.base_url = f"http://{host}:{port}"
        self.session = None

    async def __aenter__(self):
        """Enter async context manager."""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Exit async context manager."""
        await self.close()

    async def connect(self):
        """Connect to the model service."""
        if self.session is None:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.timeout)
            )

    async def close(self):
        """Close the connection to the model service."""
        if self.session is not None:
            await self.session.close()
            self.session = None

    async def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None,
        json_data: Optional[Dict] = None,
        files: Optional[Dict] = None
    ) -> Dict:
        """
        Make a request to the model service.

        Args:
            method: HTTP method
            path: API path
            params: Query parameters
            data: Form data
            json_data: JSON data
            files: Files to upload

        Returns:
            Dict: Response data
        """
        if self.session is None:
            await self.connect()

        url = f"{self.base_url}{path}"

        try:
            if files:
                # Use FormData for file uploads
                form_data = aiohttp.FormData()

                # Add files
                for name, file_tuple in files.items():
                    filename, file_data, content_type = file_tuple
                    form_data.add_field(
                        name=name,
                        value=file_data,
                        filename=filename,
                        content_type=content_type
                    )

                # Add form data
                if data:
                    for name, value in data.items():
                        form_data.add_field(name=name, value=str(value))

                # Make request
                async with self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    data=form_data
                ) as response:
                    response.raise_for_status()
                    return await response.json()
            else:
                # Make request
                async with self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    data=data,
                    json=json_data
                ) as response:
                    response.raise_for_status()
                    return await response.json()

        except aiohttp.ClientResponseError as e:
            logger.error(f"HTTP error: {e.status} - {e.message}")
            raise
        except aiohttp.ClientError as e:
            logger.error(f"Client error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error making request: {e}")
            raise

    async def list_models(
        self,
        model_type: Optional[str] = None,
        limit: int = 100
    ) -> Dict:
        """
        List available models.

        Args:
            model_type: Filter by model type
            limit: Number of models to return

        Returns:
            Dict: List of models
        """
        params = {}

        if model_type:
            params['model_type'] = model_type

        params['limit'] = limit

        return await self._request(
            method="GET",
            path="/models",
            params=params
        )

    async def get_model(self, model_id: str) -> Dict:
        """
        Get model details.

        Args:
            model_id: Model ID

        Returns:
            Dict: Model details
        """
        return await self._request(
            method="GET",
            path=f"/models/{model_id}"
        )

    async def download_model(self, model_id: str) -> bytes:
        """
        Download model file.

        Args:
            model_id: Model ID

        Returns:
            bytes: Model file data
        """
        if self.session is None:
            await self.connect()

        url = f"{self.base_url}/models/{model_id}/download"

        try:
            async with self.session.get(url) as response:
                response.raise_for_status()
                return await response.read()

        except aiohttp.ClientResponseError as e:
            logger.error(f"HTTP error: {e.status} - {e.message}")
            raise
        except aiohttp.ClientError as e:
            logger.error(f"Client error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error downloading model: {e}")
            raise

    async def register_model(
        self,
        model_name: str,
        model_type: str,
        model_data: bytes,
        description: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Register a new model.

        Args:
            model_name: Model name
            model_type: Model type
            model_data: Model file data
            description: Model description
            metadata: Model metadata

        Returns:
            Dict: Registration result
        """
        # Prepare form data
        data = {
            'model_name': model_name,
            'model_type': model_type
        }

        if description:
            data['description'] = description

        if metadata:
            data['metadata'] = json.dumps(metadata)

        # Prepare files
        files = {
            'model_file': (f"{model_name}.pt", model_data, 'application/octet-stream')
        }

        return await self._request(
            method="POST",
            path="/models",
            data=data,
            files=files
        )

    async def update_model_metrics(
        self,
        model_id: str,
        metrics: Dict
    ) -> Dict:
        """
        Update model metrics.

        Args:
            model_id: Model ID
            metrics: Model metrics

        Returns:
            Dict: Update result
        """
        return await self._request(
            method="POST",
            path=f"/models/{model_id}/metrics",
            json_data=metrics
        )

    async def delete_model(self, model_id: str) -> Dict:
        """
        Delete a model.

        Args:
            model_id: Model ID

        Returns:
            Dict: Deletion result
        """
        return await self._request(
            method="DELETE",
            path=f"/models/{model_id}"
        )

    async def predict(
        self,
        model_id: str,
        features: Union[Dict, List[Dict]],
        batch: bool = False
    ) -> Dict:
        """
        Make predictions with a model.

        Args:
            model_id: Model ID
            features: Features for prediction
            batch: Whether to process as a batch

        Returns:
            Dict: Prediction result
        """
        params = {'batch': str(batch).lower()}

        return await self._request(
            method="POST",
            path=f"/models/{model_id}/predict",
            params=params,
            json_data=features
        )

    async def train_model(
        self,
        model_type: str,
        model_name: str,
        dataset_id: str,
        hyperparameters: Optional[Dict] = None,
        description: Optional[str] = None
    ) -> Dict:
        """
        Train a new model.

        Args:
            model_type: Model type
            model_name: Model name
            dataset_id: Dataset ID
            hyperparameters: Hyperparameters for training
            description: Model description

        Returns:
            Dict: Training job result
        """
        # Prepare training configuration
        training_config = {
            'model_type': model_type,
            'model_name': model_name,
            'dataset_id': dataset_id
        }

        if hyperparameters:
            training_config['hyperparameters'] = hyperparameters

        if description:
            training_config['description'] = description

        return await self._request(
            method="POST",
            path="/models/train",
            json_data=training_config
        )

    async def get_training_job(self, job_id: str) -> Dict:
        """
        Get training job status.

        Args:
            job_id: Job ID

        Returns:
            Dict: Training job status
        """
        return await self._request(
            method="GET",
            path=f"/models/training/{job_id}"
        )

    async def evaluate_model(
        self,
        model_id: str,
        dataset_id: str
    ) -> Dict:
        """
        Evaluate a model on a dataset.

        Args:
            model_id: Model ID
            dataset_id: Dataset ID

        Returns:
            Dict: Evaluation job result
        """
        return await self._request(
            method="POST",
            path=f"/models/{model_id}/evaluate",
            json_data={'dataset_id': dataset_id}
        )

    async def get_evaluation_job(self, job_id: str) -> Dict:
        """
        Get evaluation job status.

        Args:
            job_id: Job ID

        Returns:
            Dict: Evaluation job status
        """
        return await self._request(
            method="GET",
            path=f"/models/evaluation/{job_id}"
        )

    async def get_health(self) -> Dict:
        """
        Get service health.

        Returns:
            Dict: Service health
        """
        return await self._request(
            method="GET",
            path="/health"
        )

    async def get_metrics(self) -> Dict:
        """
        Get service metrics.

        Returns:
            Dict: Service metrics
        """
        return await self._request(
            method="GET",
            path="/metrics"
        )

    # Explainability methods

    async def explain_prediction(
        self,
        model_id: str,
        features: Union[Dict, List[Dict]],
        method: str = "feature_importance",
        params: Optional[Dict] = None
    ) -> Dict:
        """
        Explain a model prediction.

        Args:
            model_id: Model ID
            features: Features for prediction
            method: Explainability method
            params: Additional parameters for the explainability method

        Returns:
            Dict: Explanation result
        """
        data = {
            "model_id": model_id,
            "features": json.dumps(features),
            "method": method,
            "params": json.dumps(params or {})
        }

        return await self._request(
            method="POST",
            path="/models/explain",
            data=data
        )

    async def get_supported_explainability_methods(self, model_id: str) -> List[str]:
        """
        Get supported explainability methods for a model.

        Args:
            model_id: Model ID

        Returns:
            List[str]: List of supported explainability methods
        """
        response = await self._request(
            method="GET",
            path=f"/models/explain/methods/{model_id}"
        )

        return response.get("methods", [])

    async def generate_explanation_report(
        self,
        model_id: str,
        features: Union[Dict, List[Dict]],
        methods: Optional[List[str]] = None,
        params: Optional[Dict] = None
    ) -> Dict:
        """
        Generate a comprehensive explanation report.

        Args:
            model_id: Model ID
            features: Features for prediction
            methods: List of explainability methods to use
            params: Additional parameters for the explainability methods

        Returns:
            Dict: Explanation report
        """
        data = {
            "model_id": model_id,
            "features": json.dumps(features),
            "methods": ",".join(methods) if methods else None,
            "params": json.dumps(params or {})
        }

        return await self._request(
            method="POST",
            path="/models/explain/report",
            data=data
        )

    # Versioning methods

    async def create_version(
        self,
        model_id: str,
        version_name: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Create a new version of a model.

        Args:
            model_id: Model ID
            version_name: Version name (if None, generate automatically)
            description: Version description
            tags: List of tags for the version
            metadata: Version metadata

        Returns:
            Dict: Version information
        """
        data = {
            "model_id": model_id
        }

        if version_name:
            data["version_name"] = version_name

        if description:
            data["description"] = description

        if tags:
            data["tags"] = json.dumps(tags)

        if metadata:
            data["metadata"] = json.dumps(metadata)

        return await self._request(
            method="POST",
            path="/models/versions/create",
            data=data
        )

    async def list_versions(
        self,
        model_id: str,
        limit: int = 100,
        offset: int = 0,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> List[Dict]:
        """
        List versions for a model.

        Args:
            model_id: Model ID
            limit: Maximum number of versions to return
            offset: Offset for pagination
            sort_by: Field to sort by
            sort_order: Sort order (asc or desc)

        Returns:
            List[Dict]: List of version information
        """
        params = {
            "limit": limit,
            "offset": offset,
            "sort_by": sort_by,
            "sort_order": sort_order
        }

        result = await self._request(
            method="GET",
            path=f"/models/versions/{model_id}",
            params=params
        )

        return result.get("versions", [])

    async def get_version(
        self,
        model_id: str,
        version_id: str
    ) -> Dict:
        """
        Get version details.

        Args:
            model_id: Model ID
            version_id: Version ID

        Returns:
            Dict: Version information
        """
        return await self._request(
            method="GET",
            path=f"/models/versions/{model_id}/{version_id}"
        )

    async def update_version(
        self,
        model_id: str,
        version_id: str,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict] = None,
        status: Optional[str] = None
    ) -> Dict:
        """
        Update version information.

        Args:
            model_id: Model ID
            version_id: Version ID
            description: Version description
            tags: List of tags for the version
            metadata: Version metadata
            status: Version status

        Returns:
            Dict: Updated version information
        """
        data = {
            "model_id": model_id,
            "version_id": version_id
        }

        if description:
            data["description"] = description

        if tags:
            data["tags"] = json.dumps(tags)

        if metadata:
            data["metadata"] = json.dumps(metadata)

        if status:
            data["status"] = status

        return await self._request(
            method="POST",
            path="/models/versions/update",
            data=data
        )

    async def tag_version(
        self,
        model_id: str,
        version_id: str,
        tag: str
    ) -> Dict:
        """
        Tag a version.

        Args:
            model_id: Model ID
            version_id: Version ID
            tag: Tag name

        Returns:
            Dict: Result of tagging operation
        """
        data = {
            "model_id": model_id,
            "version_id": version_id,
            "tag": tag
        }

        return await self._request(
            method="POST",
            path="/models/versions/tag",
            data=data
        )

    async def get_version_by_tag(
        self,
        model_id: str,
        tag: str
    ) -> Optional[Dict]:
        """
        Get version by tag.

        Args:
            model_id: Model ID
            tag: Tag name

        Returns:
            Optional[Dict]: Version information or None if tag not found
        """
        result = await self._request(
            method="GET",
            path=f"/models/versions/tags/{model_id}",
            params={"tag": tag}
        )

        return result.get("version")

    async def get_version_history(
        self,
        model_id: str,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """
        Get version history for a model.

        Args:
            model_id: Model ID
            limit: Maximum number of versions to return
            offset: Offset for pagination

        Returns:
            List[Dict]: Version history
        """
        params = {
            "limit": limit,
            "offset": offset
        }

        result = await self._request(
            method="GET",
            path=f"/models/versions/history/{model_id}",
            params=params
        )

        return result.get("history", [])

    async def compare_versions(
        self,
        model_id: str,
        version_id_1: str,
        version_id_2: str,
        metrics: Optional[List[str]] = None
    ) -> Dict:
        """
        Compare two versions of a model.

        Args:
            model_id: Model ID
            version_id_1: First version ID
            version_id_2: Second version ID
            metrics: List of metrics to compare

        Returns:
            Dict: Comparison result
        """
        data = {
            "model_id": model_id,
            "version_id_1": version_id_1,
            "version_id_2": version_id_2
        }

        if metrics:
            data["metrics"] = json.dumps(metrics)

        return await self._request(
            method="POST",
            path="/models/versions/compare",
            data=data
        )

    # Lifecycle management methods

    async def get_model_stage(
        self,
        model_id: str,
        version_id: Optional[str] = None
    ) -> str:
        """
        Get the current lifecycle stage of a model.

        Args:
            model_id: Model ID
            version_id: Version ID (if None, get stage for the model)

        Returns:
            str: Lifecycle stage
        """
        params = {}

        if version_id:
            params["version_id"] = version_id

        result = await self._request(
            method="GET",
            path=f"/models/lifecycle/{model_id}",
            params=params
        )

        return result.get("stage")

    async def set_model_stage(
        self,
        model_id: str,
        stage: str,
        version_id: Optional[str] = None,
        user_id: Optional[str] = None,
        comment: Optional[str] = None
    ) -> Dict:
        """
        Set the lifecycle stage of a model.

        Args:
            model_id: Model ID
            stage: Lifecycle stage
            version_id: Version ID (if None, set stage for the model)
            user_id: User ID making the change
            comment: Comment for the stage change

        Returns:
            Dict: Stage change information
        """
        data = {
            "model_id": model_id,
            "stage": stage
        }

        if version_id:
            data["version_id"] = version_id

        if user_id:
            data["user_id"] = user_id

        if comment:
            data["comment"] = comment

        return await self._request(
            method="POST",
            path="/models/lifecycle/set_stage",
            data=data
        )

    async def request_approval(
        self,
        model_id: str,
        version_id: str,
        target_stage: str,
        user_id: Optional[str] = None,
        comment: Optional[str] = None
    ) -> Dict:
        """
        Request approval for a model version to move to a new stage.

        Args:
            model_id: Model ID
            version_id: Version ID
            target_stage: Target lifecycle stage
            user_id: User ID making the request
            comment: Comment for the approval request

        Returns:
            Dict: Approval request information
        """
        data = {
            "model_id": model_id,
            "version_id": version_id,
            "target_stage": target_stage
        }

        if user_id:
            data["user_id"] = user_id

        if comment:
            data["comment"] = comment

        return await self._request(
            method="POST",
            path="/models/lifecycle/request_approval",
            data=data
        )

    async def approve_request(
        self,
        model_id: str,
        request_id: str,
        approver_id: Optional[str] = None,
        approver_role: str = "data_scientist",
        comment: Optional[str] = None
    ) -> Dict:
        """
        Approve a stage transition request.

        Args:
            model_id: Model ID
            request_id: Approval request ID
            approver_id: Approver user ID
            approver_role: Approver role
            comment: Approval comment

        Returns:
            Dict: Updated approval request information
        """
        data = {
            "model_id": model_id,
            "request_id": request_id,
            "approver_role": approver_role
        }

        if approver_id:
            data["approver_id"] = approver_id

        if comment:
            data["comment"] = comment

        return await self._request(
            method="POST",
            path="/models/lifecycle/approve",
            data=data
        )

    async def reject_request(
        self,
        model_id: str,
        request_id: str,
        approver_id: Optional[str] = None,
        approver_role: str = "data_scientist",
        reason: Optional[str] = None
    ) -> Dict:
        """
        Reject a stage transition request.

        Args:
            model_id: Model ID
            request_id: Approval request ID
            approver_id: Approver user ID
            approver_role: Approver role
            reason: Rejection reason

        Returns:
            Dict: Updated approval request information
        """
        data = {
            "model_id": model_id,
            "request_id": request_id,
            "approver_role": approver_role
        }

        if approver_id:
            data["approver_id"] = approver_id

        if reason:
            data["reason"] = reason

        return await self._request(
            method="POST",
            path="/models/lifecycle/reject",
            data=data
        )

    async def get_approval_requests(
        self,
        model_id: str,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """
        Get approval requests for a model.

        Args:
            model_id: Model ID
            status: Filter by status (pending, approved, rejected)
            limit: Maximum number of requests to return
            offset: Offset for pagination

        Returns:
            List[Dict]: List of approval requests
        """
        params = {
            "limit": limit,
            "offset": offset
        }

        if status:
            params["status"] = status

        result = await self._request(
            method="GET",
            path=f"/models/lifecycle/approval_requests/{model_id}",
            params=params
        )

        return result.get("requests", [])

    async def add_test_result(
        self,
        model_id: str,
        version_id: str,
        test_name: str,
        test_result: str,
        metrics: Optional[Dict] = None,
        user_id: Optional[str] = None
    ) -> Dict:
        """
        Add test result for a model version.

        Args:
            model_id: Model ID
            version_id: Version ID
            test_name: Test name
            test_result: Test result (pass, fail, warning)
            metrics: Test metrics
            user_id: User ID adding the test result

        Returns:
            Dict: Test result information
        """
        data = {
            "model_id": model_id,
            "version_id": version_id,
            "test_name": test_name,
            "test_result": test_result
        }

        if metrics:
            data["metrics"] = json.dumps(metrics)

        if user_id:
            data["user_id"] = user_id

        return await self._request(
            method="POST",
            path="/models/lifecycle/add_test_result",
            data=data
        )

    async def get_test_results(
        self,
        model_id: str,
        version_id: str
    ) -> List[Dict]:
        """
        Get test results for a model version.

        Args:
            model_id: Model ID
            version_id: Version ID

        Returns:
            List[Dict]: List of test results
        """
        result = await self._request(
            method="GET",
            path=f"/models/lifecycle/test_results/{model_id}/{version_id}"
        )

        return result.get("test_results", [])

    async def get_models_by_stage(
        self,
        stage: str,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """
        Get models by lifecycle stage.

        Args:
            stage: Lifecycle stage
            limit: Maximum number of models to return
            offset: Offset for pagination

        Returns:
            List[Dict]: List of models in the specified stage
        """
        params = {
            "limit": limit,
            "offset": offset
        }

        result = await self._request(
            method="GET",
            path=f"/models/lifecycle/models_by_stage/{stage}",
            params=params
        )

        return result.get("models", [])

    async def get_stage_history(
        self,
        model_id: str,
        version_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """
        Get stage history for a model.

        Args:
            model_id: Model ID
            version_id: Filter by version ID
            limit: Maximum number of entries to return
            offset: Offset for pagination

        Returns:
            List[Dict]: Stage history
        """
        params = {
            "limit": limit,
            "offset": offset
        }

        if version_id:
            params["version_id"] = version_id

        result = await self._request(
            method="GET",
            path=f"/models/lifecycle/stage_history/{model_id}",
            params=params
        )

        return result.get("history", [])

    async def get_approval_history(
        self,
        model_id: str,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """
        Get approval history for a model.

        Args:
            model_id: Model ID
            limit: Maximum number of entries to return
            offset: Offset for pagination

        Returns:
            List[Dict]: Approval history
        """
        params = {
            "limit": limit,
            "offset": offset
        }

        result = await self._request(
            method="GET",
            path=f"/models/lifecycle/approval_history/{model_id}",
            params=params
        )

        return result.get("history", [])

    async def deprecate_model(
        self,
        model_id: str,
        user_id: Optional[str] = None,
        reason: Optional[str] = None
    ) -> Dict:
        """
        Deprecate a model.

        Args:
            model_id: Model ID
            user_id: User ID making the change
            reason: Reason for deprecation

        Returns:
            Dict: Stage change information
        """
        data = {
            "model_id": model_id
        }

        if user_id:
            data["user_id"] = user_id

        if reason:
            data["reason"] = reason

        return await self._request(
            method="POST",
            path="/models/lifecycle/deprecate",
            data=data
        )

    async def archive_model(
        self,
        model_id: str,
        user_id: Optional[str] = None,
        reason: Optional[str] = None
    ) -> Dict:
        """
        Archive a model.

        Args:
            model_id: Model ID
            user_id: User ID making the change
            reason: Reason for archiving

        Returns:
            Dict: Stage change information
        """
        data = {
            "model_id": model_id
        }

        if user_id:
            data["user_id"] = user_id

        if reason:
            data["reason"] = reason

        return await self._request(
            method="POST",
            path="/models/lifecycle/archive",
            data=data
        )

    async def get_governance_rules(
        self,
        stage: Optional[str] = None
    ) -> Dict:
        """
        Get governance rules.

        Args:
            stage: Filter by lifecycle stage

        Returns:
            Dict: Governance rules
        """
        params = {}

        if stage:
            params["stage"] = stage

        return await self._request(
            method="GET",
            path="/models/lifecycle/governance_rules",
            params=params
        )

    async def update_governance_rules(
        self,
        stage: str,
        rules: Dict
    ) -> Dict:
        """
        Update governance rules for a stage.

        Args:
            stage: Lifecycle stage
            rules: Governance rules

        Returns:
            Dict: Updated governance rules
        """
        data = {
            "stage": stage,
            "rules": json.dumps(rules)
        }

        return await self._request(
            method="POST",
            path="/models/lifecycle/update_governance_rules",
            data=data
        )

    async def visualize_explanation(
        self,
        explanation: Dict,
        method: str,
        plot_type: Optional[str] = None,
        top_n: int = 10,
        title: Optional[str] = None
    ) -> Dict:
        """
        Visualize an explanation.

        Args:
            explanation: Explanation result
            method: Explainability method
            plot_type: Type of plot (for SHAP: 'bar', 'beeswarm', 'waterfall')
            top_n: Number of top features to show
            title: Plot title

        Returns:
            Dict: Visualization result
        """
        data = {
            "explanation": json.dumps(explanation),
            "method": method,
            "plot_type": plot_type,
            "top_n": top_n,
            "title": title
        }

        return await self._request(
            method="POST",
            path="/models/explain/visualize",
            data=data
        )

    async def visualize_explanation_report(
        self,
        report: Dict,
        top_n: int = 10,
        include_methods: Optional[List[str]] = None
    ) -> Dict:
        """
        Visualize a comprehensive explanation report.

        Args:
            report: Explanation report
            top_n: Number of top features to show
            include_methods: List of methods to include in visualization

        Returns:
            Dict: Visualization result
        """
        data = {
            "report": json.dumps(report),
            "top_n": top_n,
            "include_methods": ",".join(include_methods) if include_methods else None
        }

        return await self._request(
            method="POST",
            path="/models/explain/visualize_report",
            data=data
        )
