"""Exercise the Gymnasium API without an external renderer."""

from citynav.gym import CityNavSocialEnv


def main() -> None:
    with CityNavSocialEnv(ticks=2) as env:
        env.action_space.seed(42)
        observation, _ = env.reset(seed=42)
        print({name: value.shape for name, value in observation.items()})
        for _ in range(10):
            observation, reward, terminated, truncated, _ = env.step(env.action_space.sample())
            print(f"reward={reward:.3f}")
            if terminated or truncated:
                break


if __name__ == "__main__":
    main()
