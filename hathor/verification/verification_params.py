# SPDX-FileCopyrightText: Hathor Labs
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from dataclasses import dataclass

from hathor.conf.settings import HathorSettings
from hathor.feature_activation.feature_service import FeatureService
from hathor.feature_activation.utils import Features
from hathor.transaction import Block
from hathor.transaction.storage import TransactionStorage


@dataclass(slots=True, frozen=True, kw_only=True)
class VerificationParams:
    """Contains every parameter/setting to run a single verification."""

    nc_block_root_id: bytes | None
    skip_block_weight_verification: bool = False
    apply_mempool_restrictions: bool = False
    features: Features

    @classmethod
    def for_block(
        cls,
        *,
        settings: HathorSettings,
        feature_service: FeatureService,
        block: Block,
    ) -> VerificationParams:
        meta = block.get_metadata()
        features = Features.for_vertex(settings=settings, feature_service=feature_service, vertex=block)
        return cls(nc_block_root_id=meta.nc_block_root_id, features=features)

    @classmethod
    def for_mempool(
        cls,
        *,
        settings: HathorSettings,
        tx_storage: TransactionStorage,
        feature_service: FeatureService,
    ) -> VerificationParams:
        """Parameters for verifying transactions entering the mempool via mempool sync.

        This is the only context that applies the mempool-entry restrictions (`apply_mempool_restrictions`):
        `verify_old_timestamp`, `verify_tokens`, `verify_conflict`, and the nano method-call/seqnum checks.
        """
        best_block = tx_storage.get_best_block()
        meta = best_block.get_metadata()
        if meta.nc_block_root_id is None:
            assert best_block.is_genesis

        features = Features.for_mempool(settings=settings, feature_service=feature_service, best_block=best_block)
        return cls(
            nc_block_root_id=meta.nc_block_root_id,
            apply_mempool_restrictions=True,
            features=features,
        )

    @classmethod
    def for_relay(
        cls,
        *,
        settings: HathorSettings,
        tx_storage: TransactionStorage,
        feature_service: FeatureService,
    ) -> VerificationParams:
        """Parameters for verifying relayed and locally-created vertices (real-time relay, `on_new_tx`).

        These use the current feature states at the best block but do not apply the mempool-entry restrictions.
        """
        best_block = tx_storage.get_best_block()
        meta = best_block.get_metadata()
        if meta.nc_block_root_id is None:
            assert best_block.is_genesis

        features = Features.for_mempool(settings=settings, feature_service=feature_service, best_block=best_block)
        return cls(nc_block_root_id=meta.nc_block_root_id, features=features)

    @classmethod
    def for_apis(cls, tx_storage: TransactionStorage) -> VerificationParams:
        best_block = tx_storage.get_best_block()
        meta = best_block.get_metadata()
        return cls(nc_block_root_id=meta.nc_block_root_id, features=Features.all_enabled())
