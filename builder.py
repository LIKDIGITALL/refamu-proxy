#!/usr/bin/env python3
"""
Docker build script for PrestaPlus INAM Proxy with multi-platform support.

Usage:
    python builder.py 1.0.0 --load          # Build and load locally
    python builder.py 1.0.0 --push          # Build and push to registry
    python builder.py 1.0.0 --dry-run       # Show what would be built
    python builder.py 1.0.0 --service web   # Build only the web service
"""

import argparse
import subprocess
import sys
import os
from datetime import datetime
import json


SERVICES = {
    "api": {
        "image": "liksoft/refamu-api",
        "context": ".",
        "dockerfile": "Dockerfile",
    },
    "web": {
        "image": "liksoft/refamu-web",
        "context": "./web",
        "dockerfile": "Dockerfile",
        "pre_build": ["npm", "run", "build"],
    },
    "publisher": {
        "image": "liksoft/refamu-publisher",
        "context": ".",
        "dockerfile": "Dockerfile.publisher",
    },
    "consumer": {
        "image": "liksoft/refamu-consumer",
        "context": ".",
        "dockerfile": "Dockerfile.consumer",
    },
    "patient-consumer": {
        "image": "liksoft/refamu-patient-consumer",
        "context": ".",
        "dockerfile": "Dockerfile.patient-consumer",
    },
}


class DockerBuilder:
    def __init__(self):
        self.registry = os.getenv("DOCKER_REGISTRY", "")
        self.platforms = ["linux/amd64", "linux/arm64"]

    def run_command(self, cmd, check=True, cwd=None):
        """Execute shell command and return result"""
        print(f"Running: {' '.join(cmd)}{f' (in {cwd})' if cwd else ''}")
        try:
            result = subprocess.run(cmd, check=check, capture_output=True, text=True, cwd=cwd)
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

        result = self.run_command(["docker", "buildx", "version"], check=False)
        if result.returncode != 0:
            print("Docker buildx is not available. Please install Docker Desktop or buildx plugin.")
            sys.exit(1)

        builder_name = "multiplatform-builder"
        result = self.run_command(["docker", "buildx", "inspect", builder_name], check=False)

        if result.returncode != 0:
            print(f"Creating builder: {builder_name}")
            self.run_command([
                "docker", "buildx", "create",
                "--name", builder_name,
                "--platform", ",".join(self.platforms)
            ])

        self.run_command(["docker", "buildx", "use", builder_name])

    def generate_tags(self, image_name, version, latest=True):
        """Generate image tags"""
        tags = []
        base_name = f"{self.registry}/{image_name}" if self.registry else image_name

        tags.append(f"{base_name}:{version}")

        if latest:
            tags.append(f"{base_name}:latest")

        date_tag = datetime.now().strftime("%Y%m%d")
        tags.append(f"{base_name}:{date_tag}")

        return tags

    def build_service(self, service_name, service_config, version, push=False, platforms=None, load=False):
        """Build a single service image"""
        if platforms is None:
            platforms = self.platforms

        image_name = service_config["image"]
        context = service_config["context"]
        dockerfile = service_config["dockerfile"]

        tags = self.generate_tags(image_name, version)

        print(f"\n{'='*60}")
        print(f"Building service: {service_name} ({image_name})")
        print(f"{'='*60}")

        # Run pre-build step (e.g. npm run build for web)
        pre_build = service_config.get("pre_build")
        if pre_build:
            print(f"Running pre-build: {' '.join(pre_build)} (in {context})")
            self.run_command(pre_build, cwd=context)

        cmd = [
            "docker", "buildx", "build",
            "--platform", ",".join(platforms),
            "-f", os.path.join(context, dockerfile),
        ]

        for tag in tags:
            cmd.extend(["--tag", tag])

        cmd.extend([
            "--build-arg", f"VERSION={version}",
            "--build-arg", f"BUILD_DATE={datetime.now().isoformat()}",
        ])

        if push:
            cmd.append("--push")
            print("Building and pushing to registry...")
        elif load:
            if len(platforms) > 1:
                print("Warning: --load cannot be used with multiple platforms. Using single platform.")
                platforms = [platforms[0]]
                cmd[cmd.index("--platform") + 1] = platforms[0]
            cmd.append("--load")
            print("Building and loading to local Docker...")
        else:
            print("Building (dry-run, no push/load)...")

        cmd.append(context)
        self.run_command(cmd)

        print(f"\nBuilt tags for {service_name}:")
        for tag in tags:
            print(f"  - {tag}")

        return tags

    def build_all(self, version, push=False, platforms=None, load=False, services=None):
        """Build all (or selected) services"""
        all_tags = {}
        targets = services or list(SERVICES.keys())

        for name in targets:
            if name not in SERVICES:
                print(f"Unknown service: {name}. Available: {', '.join(SERVICES.keys())}")
                sys.exit(1)
            tags = self.build_service(name, SERVICES[name], version, push, platforms, load)
            all_tags[name] = tags

        return all_tags

    def save_build_info(self, version, all_tags):
        """Save build information"""
        build_info = {
            "version": version,
            "build_date": datetime.now().isoformat(),
            "services": all_tags,
            "platforms": self.platforms,
            "registry": self.registry
        }

        with open("build-info.json", "w") as f:
            json.dump(build_info, f, indent=2)

        print("\nBuild info saved to build-info.json")


def main():
    parser = argparse.ArgumentParser(description="Build Docker images for PrestaPlus INAM Proxy")
    parser.add_argument("version", help="Version tag (e.g., 1.0.0)")
    parser.add_argument("--push", action="store_true", help="Push images to registry")
    parser.add_argument("--load", action="store_true", help="Load images to local Docker")
    parser.add_argument("--no-latest", action="store_true", help="Don't tag as latest")
    parser.add_argument("--platform", action="append", help="Target platform (can be used multiple times)")
    parser.add_argument("--registry", help="Docker registry (overrides DOCKER_REGISTRY env var)")
    parser.add_argument("--service", action="append", dest="services",
                        help=f"Build only specific service(s): {', '.join(SERVICES.keys())}")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be built without actually building")

    args = parser.parse_args()

    version = args.version
    if not version.startswith('v') and not version[0].isdigit():
        print("Warning: Version should start with 'v' or be numeric (e.g., v1.0.0 or 1.0.0)")

    builder = DockerBuilder()

    if args.registry:
        builder.registry = args.registry

    if args.platform:
        builder.platforms = args.platform

    targets = args.services or list(SERVICES.keys())

    print(f"PrestaPlus INAM Proxy - Docker Builder")
    print(f"Version:   {version}")
    print(f"Registry:  {builder.registry or 'local'}")
    print(f"Platforms: {', '.join(builder.platforms)}")
    print(f"Services:  {', '.join(targets)}")

    if args.dry_run:
        for name in targets:
            if name not in SERVICES:
                print(f"Unknown service: {name}")
                continue
            tags = builder.generate_tags(SERVICES[name]["image"], version, latest=not args.no_latest)
            print(f"\n{name}:")
            for tag in tags:
                print(f"  - {tag}")
        return

    builder.check_buildx()

    all_tags = builder.build_all(
        version=version,
        push=args.push,
        platforms=builder.platforms,
        load=args.load,
        services=args.services,
    )

    builder.save_build_info(version, all_tags)

    print(f"\nBuild completed successfully!")

    if args.push:
        print(f"Images pushed to registry: {builder.registry}")
    elif args.load:
        print("Images loaded to local Docker daemon")
    else:
        print("Use --push to push to registry or --load to load locally")


if __name__ == "__main__":
    main()
