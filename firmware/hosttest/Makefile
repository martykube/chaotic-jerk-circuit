CFLAGS = -O2 -std=gnu11 -Wall -Wno-unused-parameter
MAIN ?= ../main.c
jerk_host: $(MAIN) mock/mock.c mock/mock.h
	$(CC) $(CFLAGS) -Imock -o $@ $(MAIN) mock/mock.c -lm
