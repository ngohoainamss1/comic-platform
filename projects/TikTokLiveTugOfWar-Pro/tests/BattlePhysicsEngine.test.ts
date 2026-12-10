// [NEW] tests/BattlePhysicsEngine.test.ts
import { BattlePhysicsEngine } from '../backend/src/engine/BattlePhysicsEngine';

describe('BattlePhysicsEngine', () => {
    let engine: BattlePhysicsEngine;

    beforeEach(() => {
        engine = new BattlePhysicsEngine();
    });

    it('should start at center position 20000', () => {
        expect(engine.getPosition()).toBe(20000);
        expect(engine.getVelocity()).toBe(0);
    });

    it('should move towards left when left force is greater', () => {
        const state = engine.update(10000, 0, 1.0);
        expect(state.position).toBeLessThan(20000);
        expect(state.velocity).toBeLessThan(0);
    });

    it('should move towards right when right force is greater', () => {
        const state = engine.update(0, 10000, 1.0);
        expect(state.position).toBeGreaterThan(20000);
        expect(state.velocity).toBeGreaterThan(0);
    });

    it('should clamp boundaries at 0 and 40000', () => {
        // Push hard to left boundary
        let state = { position: 20000, velocity: 0 };
        for (let i = 0; i < 100; i++) {
            state = engine.update(1000000, 0, 0.1);
        }
        expect(state.position).toBe(0);
        expect(state.velocity).toBe(0);

        engine.reset();

        // Push hard to right boundary
        for (let i = 0; i < 100; i++) {
            state = engine.update(0, 1000000, 0.1);
        }
        expect(state.position).toBe(40000);
        expect(state.velocity).toBe(0);
    });
});
