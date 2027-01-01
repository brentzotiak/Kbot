#!/bin/bash
set -e

echo "Setting up ICP development environment..."

# Ensure Rust toolchain is installed
if ! command -v rustc &> /dev/null; then
    echo "Installing Rust via rustup..."
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
    source "$HOME/.cargo/env"
fi

# Ensure wasm32 target is installed
echo "Adding wasm32-unknown-unknown target..."
rustup target add wasm32-unknown-unknown

# Ensure DFX is installed
if ! command -v dfx &> /dev/null; then
    echo "DFX not found. Installing..."
    sh -c "$(curl -fsSL https://internetcomputer.org/install.sh)"
    export PATH="$HOME/bin:$PATH"
fi

echo "Starting local ICP network..."
dfx stop 2>/dev/null || true
dfx start --background --clean

echo "Deploying canisters..."
dfx deploy

echo "Canister deployment complete."
echo ""
echo "Widget canister ID:"
dfx canister id widget
echo "KIP-KBOT canister ID:"
dfx canister id kip_kbot
echo ""
echo "You can now interact with the canisters."
