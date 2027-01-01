#!/bin/bash
set -e

echo "Installing DFX (ICP SDK)..."
DFX_VERSION=0.19.0
curl -fsSL https://internetcomputer.org/install.sh | sh -s -- --version $DFX_VERSION

echo "Adding DFX to PATH..."
export PATH="$HOME/bin:$PATH"
echo 'export PATH="$HOME/bin:$PATH"' >> ~/.bashrc

echo "DFX installation complete. Run 'dfx --version' to verify."
