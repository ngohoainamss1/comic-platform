// [NEW] backend/engine/BattlePhysicsEngine.ts
export class BattlePhysicsEngine {
    private position: number = 20000; // 20,000m (Center)
    private velocity: number = 0;
    private maxDistance: number = 40000;
    private mass: number = 1000;
    private damping: number = 0.05;

    public update(leftForce: number, rightForce: number, dt: number): { position: number; velocity: number } {
        const netForce = leftForce - rightForce;
        const acceleration = (netForce / this.mass) - (this.damping * this.velocity);

        this.velocity += acceleration * dt;
        this.position += this.velocity * dt;

        // Clamp boundaries
        if (this.position <= 0) {
            this.position = 0;
            this.velocity = 0;
        } else if (this.position >= this.maxDistance) {
            this.position = this.maxDistance;
            this.velocity = 0;
        }

        return { position: this.position, velocity: this.velocity };
    }

    public getPosition(): number {
        return this.position;
    }

    public getVelocity(): number {
        return this.velocity;
    }

    public reset(): void {
        this.position = 20000;
        this.velocity = 0;
    }
}
