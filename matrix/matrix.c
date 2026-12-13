#include <stdio.h>
#include <stdlib.h>

#define N 256

double A[N][N];
double B[N][N];
double C[N][N];

int main() {

    // Initialize matrices
    for (int i = 0; i < N; i++) {
        for (int j = 0; j < N; j++) {
            A[i][j] = i + j + 1;
            B[i][j] = i - j + 2;
            C[i][j] = 0;
        }
    }

    // Matrix multiplication
    for (int i = 0; i < N; i++) {
        for (int j = 0; j < N; j++) {
            for (int k = 0; k < N; k++) {
                C[i][j] += A[i][k] * B[k][j];
            }
        }
    }

    // Print checksum to verify execution
    double checksum = 0;

    for (int i = 0; i < N; i++) {
        for (int j = 0; j < N; j++) {
            checksum += C[i][j];
        }
    }

    printf("Matrix multiplication completed!\n");
    printf("Checksum: %.2f\n", checksum);

    return 0;
}
