from tools.primekg import get_primekg


def main():
    # generate graph structure
    primekg = get_primekg(file_name="data/primekg/kg.csv")

    print("[x] Done! [x]")


if __name__ == "__main__":
    main()
