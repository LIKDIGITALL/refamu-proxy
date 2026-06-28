#!/usr/bin/env python3
"""
Docker build script for publisher service with multi-platform support
"""

import argparse
import subprocess
import sys
import os
from datetime import datetime
import json


class DockerBuilder:
    def __init__(self):
        self.image_name = "liksoft/likos-publisher"
        self.registry = os.getenv("DOCKER_REGISTRY", "")
        self.platforms = ["linux/amd64", "linux/arm64"]
        
    def run_command(self, cmd, check=True):
        """Execute shell command and return result"""
        print(f"Running: {' '.join(cmd)}")
        try:
            result = subprocess.run(cmd, check=check, capture_output=True, text=True)
            if result.stdout:
                print(result.stdout)
            return result
        except subprocess.CalledProcessError as e:
            print(f"Error: {e}")
            if e.stderr:
                print(f"stderr: {e.stderr}")
            if check:
                sys.exit(1)
            return e
    
    def check_buildx(self):
        """Check if buildx is available and setup builder"""
        print("Checking Docker buildx...")
        
        # Check if buildx is available
        result = self.run_command(["docker", "buildx", "version"], check=False)
        if result.returncode != 0:
            print("Docker buildx is not available. Please install Docker Desktop or buildx plugin.")
            sys.exit(1)
        
        # Create builder if it doesn't exist
        builder_name = "multiplatform-builder"
        result = self.run_command(["docker", "buildx", "inspect", builder_name], check=False)
        
        if result.returncode != 0:
            print(f"Creating builder: {builder_name}")
            self.run_command([
                "docker", "buildx", "create", 
                "--name", builder_name,
                "--platform", ",".join(self.platforms)
            ])
        
        # Use the builder
        self.run_command(["docker", "buildx", "use", builder_name])
    
    def generate_tags(self, version, latest=True):
        """Generate image tags"""
        tags = []
        base_name = f"{self.registry}/{self.image_name}" if self.registry else self.image_name
        
        # Version tag
        tags.append(f"{base_name}:{version}")
        
        # Latest tag
        if latest:
            tags.append(f"{base_name}:latest")
        
        # Date tag
        date_tag = datetime.now().strftime("%Y%m%d")
        tags.append(f"{base_name}:{date_tag}")
        
        return tags
    
    def build_image(self, version, push=False, platforms=None, load=False):
        """Build Docker image"""
        if platforms is None:
            platforms = self.platforms
        
        tags = self.generate_tags(version)
        
        # Build command
        cmd = [
            "docker", "buildx", "build",
            "--platform", ",".join(platforms),
        ]
        
        # Add tags
        for tag in tags:
            cmd.extend(["--tag", tag])
        
        # Add build arguments
        cmd.extend([
            "--build-arg", f"VERSION={version}",
            "--build-arg", f"BUILD_DATE={datetime.now().isoformat()}",
        ])
        
        # Push or load
        if push:
            cmd.append("--push")
            print(f"Building and pushing to registry...")
        elif load:
            if len(platforms) > 1:
                print("Warning: --load cannot be used with multiple platforms. Using single platform.")
                platforms = [platforms[0]]
                cmd[cmd.index("--platform") + 1] = platforms[0]
            cmd.append("--load")
            print(f"Building and loading to local Docker...")
        else:
            print(f"Building (dry-run, no push/load)...")
        
        # Add context
        cmd.append(".")
        
        # Execute build
        self.run_command(cmd)
        
        print(f"\nBuilt tags:")
        for tag in tags:
            print(f"  - {tag}")
        
        return tags
    
    def test_image(self, version):
        """Test the built image"""
        image_name = f"{self.image_name}:{version}"
        if self.registry:
            image_name = f"{self.registry}/{image_name}"
        
        print(f"\nTesting image: {image_name}")
        
        # Test health check
        test_cmd = [
            "docker", "run", "--rm", 
            "-e", "API_KEY=test-key",
            image_name,
            "python", "-c", "import publisher_service; print('Import successful')"
        ]
        
        result = self.run_command(test_cmd, check=False)
        if result.returncode == 0:
            print("✅ Image test passed")
        else:
            print("❌ Image test failed")
            return False
        
        return True
    
    def save_build_info(self, version, tags):
        """Save build information"""
        build_info = {
            "version": version,
            "build_date": datetime.now().isoformat(),
            "tags": tags,
            "platforms": self.platforms,
            "registry": self.registry
        }
        
        with open("build-info.json", "w") as f:
            json.dump(build_info, f, indent=2)
        
        print(f"\nBuild info saved to build-info.json")


def main():
    parser = argparse.ArgumentParser(description="Build Docker image for publisher service")
    parser.add_argument("version", help="Version tag for the image (e.g., v1.0.0, 1.2.3)")
    parser.add_argument("--push", action="store_true", help="Push image to registry")
    parser.add_argument("--load", action="store_true", help="Load image to local Docker")
    parser.add_argument("--no-latest", action="store_true", help="Don't tag as latest")
    parser.add_argument("--platform", action="append", help="Target platform (can be used multiple times)")
    parser.add_argument("--registry", help="Docker registry (overrides DOCKER_REGISTRY env var)")
    parser.add_argument("--test", action="store_true", help="Test the image after building")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be built without actually building")
    
    args = parser.parse_args()
    
    # Validate version format
    version = args.version
    if not version.startswith('v') and not version[0].isdigit():
        print("Warning: Version should start with 'v' or be numeric (e.g., v1.0.0 or 1.0.0)")
    
    builder = DockerBuilder()
    
    # Override registry if provided
    if args.registry:
        builder.registry = args.registry
    
    # Override platforms if provided
    if args.platform:
        builder.platforms = args.platform
    
    print(f"Building {builder.image_name}:{version}")
    print(f"Registry: {builder.registry or 'local'}")
    print(f"Platforms: {', '.join(builder.platforms)}")
    
    if args.dry_run:
        tags = builder.generate_tags(version, latest=not args.no_latest)
        print(f"\nWould create tags:")
        for tag in tags:
            print(f"  - {tag}")
        return
    
    # Setup buildx
    builder.check_buildx()
    
    # Build image
    tags = builder.build_image(
        version=version,
        push=args.push,
        platforms=builder.platforms,
        load=args.load
    )
    
    # Test image if requested and not pushing to multiple platforms
    if args.test and (args.load or not args.push):
        builder.test_image(version)
    
    # Save build info
    builder.save_build_info(version, tags)
    
    print(f"\n✅ Build completed successfully!")
    
    if args.push:
        print(f"Images pushed to registry: {builder.registry}")
    elif args.load:
        print("Image loaded to local Docker daemon")
    else:
        print("Use --push to push to registry or --load to load locally")


if __name__ == "__main__":
    main()